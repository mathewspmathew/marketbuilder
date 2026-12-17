"""Wire the nodes into a LangGraph pipeline and run a report."""
from __future__ import annotations

import threading
import traceback
from datetime import datetime, timezone
from functools import partial

from langgraph.graph import END, START, StateGraph

from mb.config import Settings, get_settings
from mb.pipeline import nodes
from mb.pipeline.nodes import Deps, State
from mb.sources.apify import Apify
from mb.sources.budget import Budget
from mb.sources.openrouter import OpenRouter
from mb.store import Store

STEPS = ["load_client", "collect_ads", "collect_posts", "normalize", "score", "pick_winners",
         "analyze_winners", "patterns_and_gaps", "write_ideas", "diff", "save_report"]


def build_graph(d: Deps):
    g = StateGraph(State)
    for name in STEPS:
        fn = getattr(nodes, name)

        def wrapped(state, _fn=fn, _name=name):
            d.on_step(_name)
            return _fn(state, d)

        g.add_node(name, wrapped)
    g.add_edge(START, "load_client")
    # ads and Instagram posts are fetched in parallel, then joined
    g.add_edge("load_client", "collect_ads")
    g.add_edge("load_client", "collect_posts")
    g.add_edge(["collect_ads", "collect_posts"], "normalize")
    for a, b in zip(STEPS[3:], STEPS[4:]):
        g.add_edge(a, b)
    g.add_edge("save_report", END)
    return g.compile()


def run_report(run_id: int, settings: Settings | None = None, spend_cap_usd: float | None = None) -> None:
    """Run the whole pipeline for an existing run row. Marks the run failed on error."""
    s = settings or get_settings()
    store = Store(s.db_path)
    budget = Budget(spend_cap_usd or s.run_spend_cap_usd)
    try:
        d = Deps(
            store=store,
            apify=Apify(s.apify_token, s.raw_dir, s.freshness_hours),
            llm=OpenRouter(s.openrouter_api_key, s.llm_model, s.raw_dir),
            budget=budget,
            media_dir=s.data_dir / "media",
            now=datetime.now(timezone.utc),
            on_step=lambda step: store.update_run(run_id, step=step),
        )
        build_graph(d).invoke({"run_id": run_id, "warnings": []})
    except Exception as e:
        store.update_run(run_id, status="failed", error=f"{type(e).__name__}: {e}\n{traceback.format_exc()[-1500:]}",
                         cost_usd=round(budget.spent_usd, 4),
                         finished_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    finally:
        for line in budget.lines:
            store.log_cost(run_id, line["provider"], line["op"], line["cost_usd"],
                           {k: v for k, v in line.items() if k not in ("provider", "op", "cost_usd")})


def start_report(client_id: int, spend_cap_usd: float | None = None) -> int:
    """Create a run and start it in a background thread. Returns the run id."""
    s = get_settings()
    run_id = Store(s.db_path).start_run(client_id)
    threading.Thread(target=run_report, args=(run_id, s, spend_cap_usd), daemon=True).start()
    return run_id

"""Streamlit app for the agency: manage clients and competitors, run reports, view and download them.

Run with:  uv run streamlit run mb/ui/app.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # let `streamlit run` find the mb package

import streamlit as st

from mb.config import get_settings
from mb.pipeline.graph import STEPS, start_report
from mb.report.render import load_report, render_html
from mb.store import Store

KINDS = {"online": "Online seller", "store": "Physical store", "mall": "Shopping mall"}
STEP_LABEL = {
    "starting": "Starting", "load_client": "Loading client", "collect_ads": "Pulling competitor ads",
    "collect_posts": "Pulling Instagram posts", "normalize": "Cleaning data and saving previews",
    "score": "Scoring ads and posts", "pick_winners": "Picking winners", "analyze_winners": "Claude: why winners work",
    "patterns_and_gaps": "Claude: patterns and gaps", "write_ideas": "Claude: writing ad ideas",
    "diff": "Comparing with last week", "save_report": "Saving report", "done": "Done",
}

st.set_page_config(page_title="Competitor Ad Intelligence", page_icon="📊", layout="wide")
settings = get_settings()
store = Store(settings.db_path)


def competitor_editor(key: str, rows: list[dict]) -> list[dict]:
    st.caption("Facebook: a page link, a Meta Ad Library link, or just the brand name. Instagram: handle without @.")
    data = [{"name": r.get("name", ""), "fb_ref": r.get("fb_ref", ""), "ig_handle": r.get("ig_handle", "")} for r in rows]
    data += [{"name": "", "fb_ref": "", "ig_handle": ""} for _ in range(max(0, 5 - len(data)))]
    edited = st.data_editor(
        data, key=key, num_rows="dynamic", width="stretch",
        column_config={
            "name": st.column_config.TextColumn("Competitor name", required=False),
            "fb_ref": st.column_config.TextColumn("Facebook page / Ad Library link / brand name"),
            "ig_handle": st.column_config.TextColumn("Instagram handle"),
        })
    return [r for r in edited if (r.get("name") or "").strip()]


def client_fields(prefix: str, c: dict | None = None) -> dict:
    c = c or {}
    col1, col2 = st.columns(2)
    with col1:
        name = st.text_input("Client name", c.get("name", ""), key=f"{prefix}_name")
        kind = st.selectbox("Type", list(KINDS), format_func=KINDS.get, key=f"{prefix}_kind",
                            index=list(KINDS).index(c["kind"]) if c.get("kind") in KINDS else 0)
        city = st.text_input("City", c.get("city", ""), key=f"{prefix}_city")
        category = st.text_input("Category (e.g. ethnic wear, bakery, mall)", c.get("category", ""), key=f"{prefix}_cat")
    with col2:
        fb_ref = st.text_input("Client's Facebook page / brand name", c.get("fb_ref", ""), key=f"{prefix}_fb")
        ig = st.text_input("Client's Instagram handle", c.get("ig_handle", ""), key=f"{prefix}_ig")
        notes = st.text_area("Notes for the AI (goals, offers, audience)", c.get("notes", ""), key=f"{prefix}_notes",
                             height=122)
    return {"name": name.strip(), "kind": kind, "city": city, "category": category, "fb_ref": fb_ref,
            "ig_handle": ig, "notes": notes}


# ---- sidebar ---------------------------------------------------------------------------
clients = store.list_clients()
with st.sidebar:
    st.title("📊 Ad Intelligence")
    options = ["➕ New client"] + [f"{c['name']}  ·  {KINDS.get(c['kind'], c['kind'])}" for c in clients]
    default = st.session_state.get("selected", 1 if clients else 0)
    choice = st.radio("Clients", range(len(options)), format_func=lambda i: options[i],
                      index=min(default, len(options) - 1))
    st.session_state["selected"] = choice
    st.divider()
    st.caption(f"Model: {settings.llm_model}  \nSpend cap per report: ${settings.run_spend_cap_usd:.2f}")

# ---- new client --------------------------------------------------------------------------
if choice == 0:
    st.header("New client")
    fields = client_fields("new")
    st.subheader("Competitors (3–5)")
    comps = competitor_editor("new_comps", [])
    if st.button("Save client", type="primary"):
        if not fields["name"]:
            st.error("Client name is required.")
        elif not comps:
            st.error("Add at least one competitor.")
        else:
            cid = store.add_client(**fields)
            store.set_competitors(cid, comps)
            names = sorted(c["name"] for c in store.list_clients())
            st.session_state["selected"] = names.index(fields["name"]) + 1
            st.rerun()
    st.stop()

client = clients[choice - 1]
cid = client["id"]
st.header(client["name"])
st.caption(" · ".join(x for x in [KINDS.get(client["kind"]), client.get("city"), client.get("category")] if x))

runs = store.list_runs(cid)
running = next((r for r in runs if r["status"] == "running"), None)
tab_report, tab_run, tab_setup = st.tabs(["Report", "Run & history", "Client setup"])

# ---- run & history -------------------------------------------------------------------------
with tab_run:
    if running:
        step = running.get("step") or "starting"
        idx = STEPS.index(step) + 1 if step in STEPS else 0
        st.info(f"Report running: **{STEP_LABEL.get(step, step)}** (step {idx} of {len(STEPS)}). "
                "Usually 3–6 minutes. This page refreshes by itself.")
        st.progress(idx / len(STEPS))
    else:
        c1, c2 = st.columns([1, 3])
        cap = c1.number_input("Spend cap (USD)", 0.5, 10.0, settings.run_spend_cap_usd, 0.5)
        c2.write("")
        c2.write("")
        if c2.button("▶ Run report", type="primary"):
            start_report(cid, cap)
            time.sleep(1)
            st.rerun()

    if runs:
        st.subheader("History")
        st.dataframe([{
            "Run": r["id"], "Started (UTC)": r["started_at"].replace("T", " ")[:16], "Status": r["status"],
            "Step": STEP_LABEL.get(r["step"] or "", r["step"]), "Cost (USD)": round(r["cost_usd"] or 0, 2),
        } for r in runs], hide_index=True, width="stretch")
        failed = [r for r in runs if r["status"] == "failed"]
        if failed:
            with st.expander(f"Last error (run {failed[0]['id']})"):
                st.code(failed[0]["error"] or "")

# ---- client setup ------------------------------------------------------------------------------
with tab_setup:
    fields = client_fields(f"edit{cid}", client)
    st.subheader("Competitors")
    comps = competitor_editor(f"comps{cid}", store.list_competitors(cid))
    c1, c2 = st.columns([1, 5])
    if c1.button("Save changes", type="primary"):
        store.update_client(cid, **fields)
        store.set_competitors(cid, comps)
        st.success("Saved.")
        st.rerun()
    with c2.popover("Delete client"):
        st.write("This deletes the client, its competitors and all its reports.")
        if st.button("Yes, delete", type="secondary"):
            store.delete_client(cid)
            st.session_state["selected"] = 0
            st.rerun()

# ---- report ----------------------------------------------------------------------------------------
with tab_report:
    done = [r for r in runs if r["status"] == "done"]
    if not done:
        st.write("No finished report yet. Go to **Run & history** and press **Run report**.")
    else:
        labels = {r["id"]: f"Run {r['id']} · {(r['finished_at'] or '')[:16].replace('T', ' ')} UTC" for r in done}
        run_id = st.selectbox("Report", list(labels), format_func=labels.get)
        html = render_html(load_report(store, run_id))
        safe = "".join(ch if ch.isalnum() else "-" for ch in client["name"].lower())
        st.download_button("⬇ Download report (HTML)", html, file_name=f"{safe}-report-{run_id}.html", mime="text/html")
        st.iframe(html, height=2600)

if running:
    time.sleep(4)
    st.rerun()

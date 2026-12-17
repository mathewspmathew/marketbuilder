"""Settings, read once from the environment (.env)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
SEED_DB = ROOT / "seed" / "mb.sqlite"  # reports bundled with the repo: loaded into an empty store
load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    apify_token: str
    openrouter_api_key: str
    llm_model: str
    run_spend_cap_usd: float
    freshness_hours: float
    data_dir: Path
    database_url: str = ""

    @property
    def db_path(self) -> Path:
        return self.data_dir / "mb.sqlite"

    @property
    def store_target(self) -> str | Path:
        """Postgres (DATABASE_URL, e.g. Neon) when set, else the local SQLite file."""
        return self.database_url or self.db_path


def get_settings() -> Settings:
    data_dir = Path(os.getenv("MB_DATA_DIR", ROOT / "data"))
    data_dir.mkdir(parents=True, exist_ok=True)
    return Settings(
        apify_token=os.getenv("APIFY_TOKEN", ""),
        openrouter_api_key=os.getenv("OPENROUTER_API_KEY", ""),
        llm_model=os.getenv("LLM_MODEL", "anthropic/claude-sonnet-5.5"),
        run_spend_cap_usd=float(os.getenv("RUN_SPEND_CAP_USD", "3.0")),
        freshness_hours=float(os.getenv("FRESHNESS_HOURS", "144")),
        data_dir=data_dir,
        database_url=os.getenv("DATABASE_URL", "").strip(),
    )


def open_store(settings: Settings | None = None, seed: bool = True):
    """The app's store. An empty one is first filled from the bundled seed (once per database)."""
    from mb.importer import import_sqlite
    from mb.store import Store

    s = settings or get_settings()
    store = Store(s.store_target)
    if seed and SEED_DB.exists() and store.is_empty():
        import_sqlite(SEED_DB, store)
    if seed:  # the app is starting: no report from an earlier process is still running
        store.fail_stale_runs()
    return store

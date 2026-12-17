"""Settings, read once from the environment (.env)."""
from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
SEED_DIR = ROOT / "seed"  # reports bundled with the repo so a fresh (cloud) app starts with them
load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    apify_token: str
    openrouter_api_key: str
    llm_model: str
    run_spend_cap_usd: float
    freshness_hours: float
    data_dir: Path

    @property
    def db_path(self) -> Path:
        return self.data_dir / "mb.sqlite"

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"


def get_settings() -> Settings:
    data_dir = Path(os.getenv("MB_DATA_DIR", ROOT / "data"))
    data_dir.mkdir(parents=True, exist_ok=True)
    if not (data_dir / "mb.sqlite").exists() and (SEED_DIR / "mb.sqlite").exists():
        shutil.copytree(SEED_DIR, data_dir, dirs_exist_ok=True)
    return Settings(
        apify_token=os.getenv("APIFY_TOKEN", ""),
        openrouter_api_key=os.getenv("OPENROUTER_API_KEY", ""),
        llm_model=os.getenv("LLM_MODEL", "anthropic/claude-sonnet-5.5"),
        run_spend_cap_usd=float(os.getenv("RUN_SPEND_CAP_USD", "3.0")),
        freshness_hours=float(os.getenv("FRESHNESS_HOURS", "144")),
        data_dir=data_dir,
    )

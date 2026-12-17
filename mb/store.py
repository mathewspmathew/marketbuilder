"""SQLite store for clients, runs and derived data. Raw provider data lives in files (see sources/)."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

SCHEMA = """
CREATE TABLE IF NOT EXISTS clients (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    kind TEXT NOT NULL,            -- mall | online | store
    city TEXT,
    category TEXT,
    fb_ref TEXT,                   -- page URL, Ad Library URL or brand name
    ig_handle TEXT,
    notes TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS competitors (
    id INTEGER PRIMARY KEY,
    client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    fb_ref TEXT,
    ig_handle TEXT
);
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY,
    client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL,          -- running | done | failed
    step TEXT,
    cost_usd REAL DEFAULT 0,
    warnings TEXT DEFAULT '[]',
    error TEXT
);
CREATE TABLE IF NOT EXISTS raw_index (
    id INTEGER PRIMARY KEY,
    run_id INTEGER REFERENCES runs(id) ON DELETE CASCADE,
    provider TEXT NOT NULL,
    op TEXT NOT NULL,
    account TEXT,
    path TEXT NOT NULL,
    from_cache INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS ads (
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    account TEXT NOT NULL,         -- 'client' or competitor name
    is_client INTEGER NOT NULL,
    ad_id TEXT NOT NULL,
    page_name TEXT,
    start_date TEXT,
    days_running INTEGER,
    copies INTEGER,
    is_active INTEGER,
    format TEXT,
    title TEXT,
    body TEXT,
    cta TEXT,
    link_url TEXT,
    thumb_path TEXT,
    platforms TEXT,
    score REAL,
    proven INTEGER,
    PRIMARY KEY (run_id, ad_id)
);
CREATE TABLE IF NOT EXISTS posts (
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    account TEXT NOT NULL,
    is_client INTEGER NOT NULL,
    post_id TEXT NOT NULL,         -- shortcode
    url TEXT,
    kind TEXT,                     -- reel | image | carousel
    caption TEXT,
    likes INTEGER,
    comments INTEGER,
    views INTEGER,
    posted_at TEXT,
    is_pinned INTEGER,
    duration_s REAL,
    top_comments TEXT,             -- JSON list of strings
    thumb_path TEXT,
    metric TEXT,                   -- views | likes
    typical REAL,
    outlier_score REAL,
    PRIMARY KEY (run_id, post_id)
);
CREATE TABLE IF NOT EXISTS analyses (
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,            -- winners | patterns | ideas | diff
    data TEXT NOT NULL,
    PRIMARY KEY (run_id, kind)
);
CREATE TABLE IF NOT EXISTS cost_log (
    id INTEGER PRIMARY KEY,
    run_id INTEGER,
    ts TEXT NOT NULL,
    provider TEXT NOT NULL,
    op TEXT NOT NULL,
    cost_usd REAL NOT NULL,
    meta TEXT
);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        with self.conn() as c:
            c.executescript(SCHEMA)

    @contextmanager
    def conn(self) -> Iterator[sqlite3.Connection]:
        c = sqlite3.connect(self.db_path, timeout=30)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys = ON")
        try:
            yield c
            c.commit()
        finally:
            c.close()

    # ---- clients -------------------------------------------------------
    def add_client(self, name: str, kind: str, city: str = "", category: str = "",
                   fb_ref: str = "", ig_handle: str = "", notes: str = "") -> int:
        with self.conn() as c:
            cur = c.execute(
                "INSERT INTO clients (name, kind, city, category, fb_ref, ig_handle, notes, created_at)"
                " VALUES (?,?,?,?,?,?,?,?)",
                (name, kind, city, category, fb_ref, clean_handle(ig_handle), notes, now_iso()))
            return cur.lastrowid

    def update_client(self, client_id: int, **fields: Any) -> None:
        if "ig_handle" in fields:
            fields["ig_handle"] = clean_handle(fields["ig_handle"])
        cols = ", ".join(f"{k} = ?" for k in fields)
        with self.conn() as c:
            c.execute(f"UPDATE clients SET {cols} WHERE id = ?", (*fields.values(), client_id))

    def delete_client(self, client_id: int) -> None:
        with self.conn() as c:
            c.execute("DELETE FROM clients WHERE id = ?", (client_id,))

    def list_clients(self) -> list[dict]:
        with self.conn() as c:
            return [dict(r) for r in c.execute("SELECT * FROM clients ORDER BY name")]

    def get_client(self, client_id: int) -> dict | None:
        with self.conn() as c:
            r = c.execute("SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()
            return dict(r) if r else None

    def set_competitors(self, client_id: int, competitors: list[dict]) -> None:
        with self.conn() as c:
            c.execute("DELETE FROM competitors WHERE client_id = ?", (client_id,))
            for comp in competitors:
                if not (comp.get("name") or "").strip():
                    continue
                c.execute("INSERT INTO competitors (client_id, name, fb_ref, ig_handle) VALUES (?,?,?,?)",
                          (client_id, comp["name"].strip(), (comp.get("fb_ref") or "").strip(),
                           clean_handle(comp.get("ig_handle") or "")))

    def list_competitors(self, client_id: int) -> list[dict]:
        with self.conn() as c:
            return [dict(r) for r in c.execute(
                "SELECT * FROM competitors WHERE client_id = ? ORDER BY id", (client_id,))]

    # ---- runs ----------------------------------------------------------
    def start_run(self, client_id: int) -> int:
        with self.conn() as c:
            return c.execute("INSERT INTO runs (client_id, started_at, status, step) VALUES (?,?,?,?)",
                             (client_id, now_iso(), "running", "starting")).lastrowid

    def update_run(self, run_id: int, **fields: Any) -> None:
        if "warnings" in fields and not isinstance(fields["warnings"], str):
            fields["warnings"] = json.dumps(fields["warnings"])
        cols = ", ".join(f"{k} = ?" for k in fields)
        with self.conn() as c:
            c.execute(f"UPDATE runs SET {cols} WHERE id = ?", (*fields.values(), run_id))

    def get_run(self, run_id: int) -> dict | None:
        with self.conn() as c:
            r = c.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
        if not r:
            return None
        d = dict(r)
        d["warnings"] = json.loads(d["warnings"] or "[]")
        return d

    def list_runs(self, client_id: int) -> list[dict]:
        with self.conn() as c:
            return [dict(r) for r in c.execute(
                "SELECT * FROM runs WHERE client_id = ? ORDER BY id DESC", (client_id,))]

    def previous_done_run(self, client_id: int, before_run_id: int) -> int | None:
        with self.conn() as c:
            r = c.execute("SELECT id FROM runs WHERE client_id = ? AND id < ? AND status = 'done'"
                          " ORDER BY id DESC LIMIT 1", (client_id, before_run_id)).fetchone()
            return r["id"] if r else None

    # ---- raw index & costs ----------------------------------------------
    def index_raw(self, run_id: int, provider: str, op: str, account: str, path: str, from_cache: bool) -> None:
        with self.conn() as c:
            c.execute("INSERT INTO raw_index (run_id, provider, op, account, path, from_cache) VALUES (?,?,?,?,?,?)",
                      (run_id, provider, op, account, path, int(from_cache)))

    def log_cost(self, run_id: int | None, provider: str, op: str, cost_usd: float, meta: dict | None = None) -> None:
        with self.conn() as c:
            c.execute("INSERT INTO cost_log (run_id, ts, provider, op, cost_usd, meta) VALUES (?,?,?,?,?,?)",
                      (run_id, now_iso(), provider, op, cost_usd, json.dumps(meta or {})))

    # ---- derived data ---------------------------------------------------
    def save_rows(self, table: str, rows: list[dict]) -> None:
        if not rows:
            return
        cols = list(rows[0].keys())
        sql = f"INSERT OR REPLACE INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})"
        with self.conn() as c:
            c.executemany(sql, [tuple(r[k] for k in cols) for r in rows])

    def rows(self, table: str, run_id: int, order: str = "") -> list[dict]:
        sql = f"SELECT * FROM {table} WHERE run_id = ?" + (f" ORDER BY {order}" if order else "")
        with self.conn() as c:
            return [dict(r) for r in c.execute(sql, (run_id,))]

    def save_analysis(self, run_id: int, kind: str, data: Any) -> None:
        with self.conn() as c:
            c.execute("INSERT OR REPLACE INTO analyses (run_id, kind, data) VALUES (?,?,?)",
                      (run_id, kind, json.dumps(data, ensure_ascii=False)))

    def get_analysis(self, run_id: int, kind: str) -> Any:
        with self.conn() as c:
            r = c.execute("SELECT data FROM analyses WHERE run_id = ? AND kind = ?", (run_id, kind)).fetchone()
            return json.loads(r["data"]) if r else None


def clean_handle(h: str | None) -> str:
    """'@brand', 'instagram.com/brand/' -> 'brand'."""
    h = (h or "").strip()
    if "instagram.com/" in h:
        h = h.split("instagram.com/", 1)[1]
    return h.strip("/@ ").split("/")[0].split("?")[0]

"""Store for clients, runs, derived data and files: SQLite on a laptop, Postgres (Neon) in the cloud."""
from __future__ import annotations

import json
import sqlite3
import threading
import zlib
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

SCHEMA = """
CREATE TABLE IF NOT EXISTS clients (
    id {ID},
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
    id {ID},
    client_id {INT} NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    fb_ref TEXT,
    ig_handle TEXT
);
CREATE INDEX IF NOT EXISTS competitors_client_idx ON competitors (client_id);
CREATE TABLE IF NOT EXISTS runs (
    id {ID},
    client_id {INT} NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL,          -- running | done | failed
    step TEXT,
    cost_usd {REAL} DEFAULT 0,
    warnings TEXT DEFAULT '[]',
    error TEXT
);
CREATE INDEX IF NOT EXISTS runs_client_idx ON runs (client_id, id);
CREATE TABLE IF NOT EXISTS raw_index (
    id {ID},
    run_id {INT} REFERENCES runs(id) ON DELETE CASCADE,
    provider TEXT NOT NULL,
    op TEXT NOT NULL,
    account TEXT,
    path TEXT NOT NULL,            -- key in the files table
    from_cache {INT} NOT NULL
);
CREATE INDEX IF NOT EXISTS raw_index_run_idx ON raw_index (run_id);
CREATE TABLE IF NOT EXISTS ads (
    run_id {INT} NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    account TEXT NOT NULL,         -- 'client' or competitor name
    is_client {INT} NOT NULL,
    ad_id TEXT NOT NULL,
    page_name TEXT,
    start_date TEXT,
    days_running {INT},
    copies {INT},
    is_active {INT},
    format TEXT,
    title TEXT,
    body TEXT,
    cta TEXT,
    link_url TEXT,
    thumb_path TEXT,               -- key in the files table, or a remote URL if the download failed
    platforms TEXT,
    score {REAL},
    proven {INT},
    PRIMARY KEY (run_id, ad_id)
);
CREATE TABLE IF NOT EXISTS posts (
    run_id {INT} NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    account TEXT NOT NULL,
    is_client {INT} NOT NULL,
    post_id TEXT NOT NULL,         -- shortcode
    url TEXT,
    kind TEXT,                     -- reel | image | carousel
    caption TEXT,
    likes {INT},
    comments {INT},
    views {INT},
    posted_at TEXT,
    is_pinned {INT},
    duration_s {REAL},
    top_comments TEXT,             -- JSON list of strings
    thumb_path TEXT,               -- key in the files table, or a remote URL if the download failed
    metric TEXT,                   -- views | likes
    typical {REAL},
    outlier_score {REAL},
    PRIMARY KEY (run_id, post_id)
);
CREATE TABLE IF NOT EXISTS analyses (
    run_id {INT} NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,            -- winners | patterns | ideas | diff
    data TEXT NOT NULL,
    PRIMARY KEY (run_id, kind)
);
CREATE TABLE IF NOT EXISTS cost_log (
    id {ID},
    run_id {INT},
    ts TEXT NOT NULL,
    provider TEXT NOT NULL,
    op TEXT NOT NULL,
    cost_usd {REAL} NOT NULL,
    meta TEXT
);
-- Raw provider responses (raw/...) and preview images (media/<run_id>/...), kept apart from derived tables.
CREATE TABLE IF NOT EXISTS files (
    key TEXT PRIMARY KEY,
    data {BLOB} NOT NULL,
    zipped {INT} NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT
);
"""

TABLES = ["clients", "competitors", "runs", "raw_index", "ads", "posts", "analyses", "cost_log", "files", "meta"]
PRIMARY_KEYS = {"ads": ("run_id", "ad_id"), "posts": ("run_id", "post_id"), "analyses": ("run_id", "kind"),
                "files": ("key",), "meta": ("key",)}

_pools: dict[str, Any] = {}
_pools_lock = threading.Lock()
_schema_ready: set[str] = set()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def is_postgres(target: str | Path) -> bool:
    return str(target).startswith(("postgres://", "postgresql://"))


def _pg_pool(url: str):
    from psycopg.rows import dict_row
    from psycopg_pool import ConnectionPool

    with _pools_lock:
        if url not in _pools:
            # Neon suspends idle databases and drops their connections: check each one before handing it out.
            _pools[url] = ConnectionPool(url, min_size=1, max_size=6, open=True, check=ConnectionPool.check_connection,
                                         kwargs={"row_factory": dict_row, "autocommit": False})
        return _pools[url]


class Store:
    """Clients, runs, derived data and files. SQLite when given a path (laptop, tests), Postgres when given a
    postgres:// URL (the cloud app, via DATABASE_URL). SQL is written once with ? placeholders."""

    def __init__(self, target: str | Path):
        self.pg = is_postgres(target)
        self.target = str(target)
        if self.target not in _schema_ready:
            types = ({"ID": "BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY", "INT": "BIGINT",
                      "REAL": "DOUBLE PRECISION", "BLOB": "BYTEA"} if self.pg else
                     {"ID": "INTEGER PRIMARY KEY", "INT": "INTEGER", "REAL": "REAL", "BLOB": "BLOB"})
            with self.conn() as c:
                if self.pg:
                    c.execute(SCHEMA.format(**types))
                else:
                    c.executescript(SCHEMA.format(**types))
            _schema_ready.add(self.target)

    @contextmanager
    def conn(self) -> Iterator[Any]:
        """One transaction: committed if the block finishes, rolled back if it raises."""
        if self.pg:
            with _pg_pool(self.target).connection() as c:  # commits on success, rolls back on error
                yield c
            return
        c = sqlite3.connect(self.target, timeout=30)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys = ON")
        try:
            yield c
            c.commit()
        finally:
            c.close()

    def q(self, c: Any, sql: str, params: tuple | list = ()) -> Any:
        """Run one statement on connection c and return the cursor."""
        return c.execute(sql.replace("?", "%s") if self.pg else sql, tuple(params))

    def _insert_id(self, c: Any, sql: str, params: tuple) -> int:
        return self.q(c, sql + " RETURNING id", params).fetchone()["id"]

    def upsert_sql(self, table: str, cols: list[str]) -> str:
        pk = PRIMARY_KEYS[table]
        updates = ", ".join(f"{k} = excluded.{k}" for k in cols if k not in pk) or f"{pk[0]} = excluded.{pk[0]}"
        return (f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})"
                f" ON CONFLICT ({', '.join(pk)}) DO UPDATE SET {updates}")

    def executemany(self, c: Any, sql: str, rows: list[tuple]) -> None:
        c.cursor().executemany(sql.replace("?", "%s") if self.pg else sql, rows)

    # ---- clients -------------------------------------------------------
    def add_client(self, name: str, kind: str, city: str = "", category: str = "",
                   fb_ref: str = "", ig_handle: str = "", notes: str = "") -> int:
        with self.conn() as c:
            return self._insert_id(
                c, "INSERT INTO clients (name, kind, city, category, fb_ref, ig_handle, notes, created_at)"
                   " VALUES (?,?,?,?,?,?,?,?)",
                (name, kind, city, category, fb_ref, clean_handle(ig_handle), notes, now_iso()))

    def update_client(self, client_id: int, **fields: Any) -> None:
        if "ig_handle" in fields:
            fields["ig_handle"] = clean_handle(fields["ig_handle"])
        cols = ", ".join(f"{k} = ?" for k in fields)
        with self.conn() as c:
            self.q(c, f"UPDATE clients SET {cols} WHERE id = ?", (*fields.values(), client_id))

    def delete_client(self, client_id: int) -> None:
        with self.conn() as c:
            run_ids = [r["id"] for r in self.q(c, "SELECT id FROM runs WHERE client_id = ?", (client_id,))]
            for rid in run_ids:  # preview images belong to the runs being deleted
                self.q(c, "DELETE FROM files WHERE key LIKE ?", (f"media/{rid}/%",))
            self.q(c, "DELETE FROM clients WHERE id = ?", (client_id,))

    def list_clients(self) -> list[dict]:
        with self.conn() as c:
            return [dict(r) for r in self.q(c, "SELECT * FROM clients ORDER BY name")]

    def get_client(self, client_id: int) -> dict | None:
        with self.conn() as c:
            r = self.q(c, "SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()
            return dict(r) if r else None

    def set_competitors(self, client_id: int, competitors: list[dict]) -> None:
        with self.conn() as c:
            self.q(c, "DELETE FROM competitors WHERE client_id = ?", (client_id,))
            for comp in competitors:
                if not (comp.get("name") or "").strip():
                    continue
                self.q(c, "INSERT INTO competitors (client_id, name, fb_ref, ig_handle) VALUES (?,?,?,?)",
                       (client_id, comp["name"].strip(), (comp.get("fb_ref") or "").strip(),
                        clean_handle(comp.get("ig_handle") or "")))

    def list_competitors(self, client_id: int) -> list[dict]:
        with self.conn() as c:
            return [dict(r) for r in self.q(
                c, "SELECT * FROM competitors WHERE client_id = ? ORDER BY id", (client_id,))]

    # ---- runs ----------------------------------------------------------
    def start_run(self, client_id: int) -> int:
        with self.conn() as c:
            return self._insert_id(c, "INSERT INTO runs (client_id, started_at, status, step) VALUES (?,?,?,?)",
                                   (client_id, now_iso(), "running", "starting"))

    def update_run(self, run_id: int, **fields: Any) -> None:
        if "warnings" in fields and not isinstance(fields["warnings"], str):
            fields["warnings"] = json.dumps(fields["warnings"])
        cols = ", ".join(f"{k} = ?" for k in fields)
        with self.conn() as c:
            self.q(c, f"UPDATE runs SET {cols} WHERE id = ?", (*fields.values(), run_id))

    def get_run(self, run_id: int) -> dict | None:
        with self.conn() as c:
            r = self.q(c, "SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
        if not r:
            return None
        d = dict(r)
        d["warnings"] = json.loads(d["warnings"] or "[]")
        return d

    def fail_stale_runs(self, max_age_minutes: float = 30) -> int:
        """Mark runs still 'running' after max_age_minutes as failed: their process was restarted mid-run
        (e.g. the cloud app went to sleep), so nothing will finish them. Returns how many were marked."""
        now = datetime.now(timezone.utc)
        with self.conn() as c:
            stale = [r["id"] for r in self.q(c, "SELECT id, started_at FROM runs WHERE status = 'running'").fetchall()
                     if (now - datetime.fromisoformat(r["started_at"])).total_seconds() > max_age_minutes * 60]
            for rid in stale:
                self.q(c, "UPDATE runs SET status = 'failed', error = ?, finished_at = ? WHERE id = ?",
                       ("Interrupted: the app restarted while this report was running. Run it again.", now_iso(), rid))
        return len(stale)

    def list_runs(self, client_id: int) -> list[dict]:
        with self.conn() as c:
            return [dict(r) for r in self.q(
                c, "SELECT * FROM runs WHERE client_id = ? ORDER BY id DESC", (client_id,))]

    def previous_done_run(self, client_id: int, before_run_id: int) -> int | None:
        with self.conn() as c:
            r = self.q(c, "SELECT id FROM runs WHERE client_id = ? AND id < ? AND status = 'done'"
                          " ORDER BY id DESC LIMIT 1", (client_id, before_run_id)).fetchone()
            return r["id"] if r else None

    # ---- raw index & costs ----------------------------------------------
    def index_raw(self, run_id: int, provider: str, op: str, account: str, path: str, from_cache: bool) -> None:
        with self.conn() as c:
            self.q(c, "INSERT INTO raw_index (run_id, provider, op, account, path, from_cache) VALUES (?,?,?,?,?,?)",
                   (run_id, provider, op, account, path, int(from_cache)))

    def log_cost(self, run_id: int | None, provider: str, op: str, cost_usd: float, meta: dict | None = None) -> None:
        with self.conn() as c:
            self.q(c, "INSERT INTO cost_log (run_id, ts, provider, op, cost_usd, meta) VALUES (?,?,?,?,?,?)",
                   (run_id, now_iso(), provider, op, cost_usd, json.dumps(meta or {})))

    # ---- derived data ---------------------------------------------------
    def save_rows(self, table: str, rows: list[dict]) -> None:
        if not rows:
            return
        cols = list(rows[0].keys())
        with self.conn() as c:
            self.executemany(c, self.upsert_sql(table, cols), [tuple(_plain(r[k]) for k in cols) for r in rows])

    def rows(self, table: str, run_id: int, order: str = "") -> list[dict]:
        sql = f"SELECT * FROM {table} WHERE run_id = ?" + (f" ORDER BY {order}" if order else "")
        with self.conn() as c:
            return [dict(r) for r in self.q(c, sql, (run_id,))]

    def save_analysis(self, run_id: int, kind: str, data: Any) -> None:
        with self.conn() as c:
            self.q(c, self.upsert_sql("analyses", ["run_id", "kind", "data"]),
                   (run_id, kind, json.dumps(data, ensure_ascii=False)))

    def get_analysis(self, run_id: int, kind: str) -> Any:
        with self.conn() as c:
            r = self.q(c, "SELECT data FROM analyses WHERE run_id = ? AND kind = ?", (run_id, kind)).fetchone()
            return json.loads(r["data"]) if r else None

    # ---- files (raw provider data, preview images) ------------------------
    def put_file(self, key: str, data: bytes) -> None:
        zipped = not key.endswith((".jpg", ".jpeg", ".png", ".webp"))  # images are already compressed
        with self.conn() as c:
            self.q(c, self.upsert_sql("files", ["key", "data", "zipped", "updated_at"]),
                   (key, zlib.compress(data) if zipped else data, int(zipped), now_iso()))

    def get_file(self, key: str) -> bytes | None:
        with self.conn() as c:
            r = self.q(c, "SELECT data, zipped FROM files WHERE key = ?", (key,)).fetchone()
        if not r:
            return None
        data = bytes(r["data"])
        return zlib.decompress(data) if r["zipped"] else data

    def get_files(self, keys: list[str]) -> dict[str, bytes]:
        return {k: v for k in dict.fromkeys(keys) if (v := self.get_file(k)) is not None}

    def has_file(self, key: str) -> bool:
        with self.conn() as c:
            return self.q(c, "SELECT 1 FROM files WHERE key = ?", (key,)).fetchone() is not None

    # ---- meta -----------------------------------------------------------
    def claim(self, c: Any, key: str) -> bool:
        """Set a one-time flag inside transaction c. True only for the first caller (others wait, then get False)."""
        return self.q(c, "INSERT INTO meta (key, value) VALUES (?, ?) ON CONFLICT (key) DO NOTHING RETURNING key",
                      (key, now_iso())).fetchone() is not None

    def is_empty(self) -> bool:
        with self.conn() as c:
            return self.q(c, "SELECT 1 FROM clients LIMIT 1").fetchone() is None


def _plain(v: Any) -> Any:
    """Booleans go in as 0/1: SQLite accepts True/False in an integer column, Postgres does not."""
    return int(v) if isinstance(v, bool) else v


def clean_handle(h: str | None) -> str:
    """'@brand', 'instagram.com/brand/' -> 'brand'."""
    h = (h or "").strip()
    if "instagram.com/" in h:
        h = h.split("instagram.com/", 1)[1]
    return h.strip("/@ ").split("/")[0].split("?")[0]

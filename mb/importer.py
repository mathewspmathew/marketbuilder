"""Move data into the current store: a SQLite seed (bundled with the repo, loaded into an empty cloud database)
and, once, the media/ and raw/ folders that older versions wrote to disk."""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

from mb.images import media_key, shrink
from mb.store import TABLES, Store

ID_TABLES = ["clients", "competitors", "runs", "raw_index", "cost_log"]


def import_sqlite(src: Path, store: Store, flag: str = "seed_imported") -> bool:
    """Copy every row of the SQLite store at src into store, in one transaction, once (guarded by a meta flag).
    Rows whose key already exists are skipped. Returns True if this call did the import."""
    with sqlite3.connect(f"file:{src}?mode=ro", uri=True) as s:
        s.row_factory = sqlite3.Row
        present = {r[0] for r in s.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        with store.conn() as c:
            if not store.claim(c, flag):
                return False
            for table in TABLES:
                if table not in present or table == "meta":
                    continue
                rows = s.execute(f"SELECT * FROM {table}").fetchall()
                if not rows:
                    continue
                cols = rows[0].keys()
                sql = (f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})"
                       " ON CONFLICT DO NOTHING")
                store.executemany(c, sql, [tuple(r) for r in rows])
            if store.pg:  # explicit ids were inserted: move each id sequence past them
                for t in ID_TABLES:
                    store.q(c, f"SELECT setval(pg_get_serial_sequence('{t}', 'id'),"
                               f" COALESCE((SELECT max(id) FROM {t}), 0) + 1, false)")
    return True


def import_legacy_files(data_dir: Path, store: Store) -> int:
    """Load data_dir/media and data_dir/raw into the files table (images shrunk) and point rows at the new keys.
    Safe to run again. Returns the number of files stored."""
    n = 0
    for sub in ("media", "raw"):
        for f in sorted((data_dir / sub).rglob("*")):
            if not f.is_file():
                continue
            key = f.relative_to(data_dir).as_posix()
            data = f.read_bytes()
            if sub == "media":
                try:
                    data = shrink(data)
                except OSError:
                    continue
            store.put_file(key, data)
            n += 1
    with store.conn() as c:
        for table in ("ads", "posts"):
            idcol = "ad_id" if table == "ads" else "post_id"
            for r in store.q(c, f"SELECT run_id, {idcol}, thumb_path FROM {table}").fetchall():
                key = media_key(r["thumb_path"])
                if key != r["thumb_path"]:
                    store.q(c, f"UPDATE {table} SET thumb_path = ? WHERE run_id = ? AND {idcol} = ?",
                            (key, r["run_id"], r[idcol]))
        for r in store.q(c, "SELECT id, path FROM raw_index").fetchall():
            parts = Path(r["path"]).parts
            if "raw" in parts and not r["path"].startswith("raw/"):
                store.q(c, "UPDATE raw_index SET path = ? WHERE id = ?",
                        ("/".join(parts[parts.index("raw"):]), r["id"]))
    return n


if __name__ == "__main__":
    # uv run python -m mb.importer data         -> load old data/media + data/raw into the configured store
    # uv run python -m mb.importer seed/mb.sqlite -> copy a SQLite store into the configured store (e.g. Neon)
    from mb.config import get_settings, open_store

    src = Path(sys.argv[1])
    store = open_store(get_settings(), seed=False)
    if src.is_dir():
        print(f"stored {import_legacy_files(src, store)} files")
    else:
        print("imported" if import_sqlite(src, store, flag=f"import:{src.name}") else "already imported")

import io
import sqlite3

from PIL import Image

from mb.images import media_key, shrink
from mb.importer import import_legacy_files, import_sqlite
from mb.store import Store


def jpeg(w=1200, h=900) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (w, h), "red").save(out, "JPEG")
    return out.getvalue()


def test_roundtrip_on_both_databases(target):
    s = Store(target)
    cid = s.add_client("Acme", "online", "Kochi", "tea", ig_handle="@acme")
    s.set_competitors(cid, [{"name": "Rival", "ig_handle": "rival"}])
    r1 = s.start_run(cid)
    # booleans and big counts, as the pipeline produces them
    ad = {"run_id": r1, "account": "Rival", "is_client": False, "ad_id": "1", "is_active": True,
          "days_running": 40, "score": 1.5, "thumb_path": f"media/{r1}/ad_1.jpg"}
    s.save_rows("ads", [ad])
    s.save_rows("ads", [{**ad, "score": 2.5}])  # same key again: replaced, not duplicated
    s.save_rows("posts", [{"run_id": r1, "account": "Rival", "is_client": 0, "post_id": "p", "views": 5_000_000_000}])
    rows = s.rows("ads", r1)
    assert len(rows) == 1 and rows[0]["score"] == 2.5 and rows[0]["is_client"] == 0 and rows[0]["is_active"] == 1
    assert s.rows("posts", r1)[0]["views"] == 5_000_000_000
    s.save_analysis(r1, "ideas", [{"title": "é"}])
    s.save_analysis(r1, "ideas", [{"title": "two"}])
    assert s.get_analysis(r1, "ideas") == [{"title": "two"}]
    s.update_run(r1, status="done", warnings=["w"])
    assert s.previous_done_run(cid, s.start_run(cid)) == r1
    s.log_cost(r1, "apify", "op", 0.1, {"items": 3})
    s.index_raw(r1, "apify", "op", "Rival", "raw/apify/x.json", True)

    s.put_file("raw/apify/x.json", b'{"a": 1}' * 100)
    s.put_file(f"media/{r1}/ad_1.jpg", b"\xff\xd8jpg")
    assert s.get_file("raw/apify/x.json") == b'{"a": 1}' * 100
    assert s.has_file(f"media/{r1}/ad_1.jpg") and not s.has_file("nope")
    assert s.get_files([f"media/{r1}/ad_1.jpg", "nope"]) == {f"media/{r1}/ad_1.jpg": b"\xff\xd8jpg"}

    s.delete_client(cid)
    assert s.list_runs(cid) == [] and s.rows("ads", r1) == []  # cascades
    assert not s.has_file(f"media/{r1}/ad_1.jpg")  # the run's images go too
    assert s.has_file("raw/apify/x.json")  # raw cache stays (shared, freshness-checked)


def test_seed_import_copies_everything_once_and_ids_continue(target, tmp_path):
    seed = tmp_path / "seed.sqlite"
    src = Store(seed)
    cid = src.add_client("Plum", "online")
    rid = src.start_run(cid)
    src.save_rows("ads", [{"run_id": rid, "account": "A", "is_client": 0, "ad_id": "9", "thumb_path": "media/1/a.jpg"}])
    src.put_file("media/1/a.jpg", b"img")

    dst = Store(target)
    assert dst.is_empty()
    assert import_sqlite(seed, dst) is True
    assert import_sqlite(seed, dst) is False  # flag set: never twice
    assert [c["name"] for c in dst.list_clients()] == ["Plum"]
    assert dst.rows("ads", rid)[0]["ad_id"] == "9" and dst.get_file("media/1/a.jpg") == b"img"
    assert dst.add_client("New", "online") == cid + 1  # id sequence moved past imported rows
    assert dst.start_run(cid) == rid + 1


def test_legacy_files_are_loaded_and_rows_repointed(tmp_path):
    data = tmp_path / "data"
    (data / "media" / "1").mkdir(parents=True)
    (data / "raw" / "apify").mkdir(parents=True)
    (data / "media" / "1" / "ad_9.jpg").write_bytes(jpeg())
    (data / "raw" / "apify" / "k.json").write_text("{}")
    s = Store(data / "mb.sqlite")
    rid = s.start_run(s.add_client("Plum", "online"))
    s.save_rows("ads", [{"run_id": rid, "account": "A", "is_client": 0, "ad_id": "9",
                         "thumb_path": "/home/x/data/media/1/ad_9.jpg"}])
    s.index_raw(rid, "apify", "op", "A", "/home/x/data/raw/apify/k.json", False)

    assert import_legacy_files(data, s) == 2
    assert s.rows("ads", rid)[0]["thumb_path"] == "media/1/ad_9.jpg"
    with sqlite3.connect(data / "mb.sqlite") as c:
        assert c.execute("SELECT path FROM raw_index").fetchone()[0] == "raw/apify/k.json"
    with Image.open(io.BytesIO(s.get_file("media/1/ad_9.jpg"))) as im:
        assert max(im.size) == 640


def test_shrink_and_media_key():
    with Image.open(io.BytesIO(shrink(jpeg(2000, 1000)))) as im:
        assert im.size == (640, 320) and im.format == "JPEG"
    assert media_key("/home/someone/data/media/1/ad_9.jpg") == "media/1/ad_9.jpg"
    assert media_key("media/1/ad_9.jpg") == "media/1/ad_9.jpg"
    assert media_key("https://cdn.example.com/media/1/x.jpg") == "https://cdn.example.com/media/1/x.jpg"
    assert media_key("/x/media/../../etc/passwd") == "/x/media/../../etc/passwd"  # left alone, never resolved


def test_runs_left_running_by_a_restart_are_marked_failed(target):
    s = Store(target)
    cid = s.add_client("Acme", "online")
    old, fresh = s.start_run(cid), s.start_run(cid)
    s.update_run(old, started_at="2026-01-01T00:00:00+00:00")
    assert s.fail_stale_runs(30) == 1
    assert s.get_run(old)["status"] == "failed" and "Interrupted" in s.get_run(old)["error"]
    assert s.get_run(fresh)["status"] == "running"

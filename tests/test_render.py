from mb.report.render import render_html


def test_report_escapes_scraped_text_and_blocks_bad_links():
    evil = '<script>alert(1)</script>'
    R = {
        "run": {"started_at": "2026-12-17T00:00:00", "finished_at": None, "warnings": [evil]},
        "client": {"name": evil, "kind": "online", "city": "Kochi", "category": "tea"},
        "competitors": [],
        "ads": {"1": {"ad_id": "1", "account": "A", "days_running": 40, "copies": 2, "format": "VIDEO",
                      "body": evil, "title": None, "thumb_path": "javascript:alert(1)"}},
        "posts": {"p": {"post_id": "p", "account": "A", "kind": "reel", "url": "javascript:alert(1)",
                        "outlier_score": 5.0, "is_client": 0, "metric": "views", "views": 5000, "typical": 1000,
                        "caption": evil, "thumb_path": None, "posted_at": "2026-12-01"}},
        "winners": [{"source_id": "ad:1", "account": "A", "hook": evil}],
        "patterns": {"summary": evil, "snapshot": [], "gaps": [{"gap": evil, "evidence": ["ad:1"]}]},
        "ideas": [{"title": evil, "hooks": [evil], "script": [evil], "based_on": ["ad:1", "post:p"]}],
        "diff": {},
    }
    html = render_html(R)
    assert "<script>" not in html
    assert "javascript:" not in html
    assert "facebook.com/ads/library/?id=1" in html  # citations become links


def test_media_saved_on_another_machine_is_found_under_this_data_dir(tmp_path):
    from mb.report.render import local_media

    (tmp_path / "media" / "1").mkdir(parents=True)
    (tmp_path / "media" / "1" / "ad_9.jpg").write_bytes(b"jpg")
    assert local_media("/home/someone/else/data/media/1/ad_9.jpg", tmp_path) == tmp_path / "media" / "1" / "ad_9.jpg"
    assert local_media("/x/media/1/missing.jpg", tmp_path) is None
    assert local_media("/x/media/../../etc/passwd", tmp_path) is None
    assert local_media("https://cdn.example.com/media/1/ad_9.jpg", tmp_path) is None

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



def test_stored_previews_are_embedded_and_missing_ones_fall_back_to_the_link():
    from mb.report.render import _img

    R = {"images": {"media/1/ad_9.jpg": b"jpg"}}
    assert "data:image/jpeg;base64,anBn" in _img("media/1/ad_9.jpg", R)
    assert 'src="https://cdn.example.com/x.jpg"' in _img("https://cdn.example.com/x.jpg", R)
    assert 'src="#"' in _img("media/1/missing.jpg", R)  # never read from disk


def test_only_this_runs_preview_keys_are_embedded():
    from mb.report.render import is_preview_key

    assert is_preview_key("media/7/ad_123.jpg", 7)
    assert not is_preview_key("media/8/ad_123.jpg", 7)
    assert not is_preview_key("raw/openrouter/abc.json", 7)
    assert not is_preview_key("media/7/../../raw/x.jpg", 7)
    assert not is_preview_key(None, 7)


def test_scraped_thumbnail_that_is_not_a_link_is_dropped():
    from mb.pipeline.nodes import _download

    assert _download("raw/openrouter/abc.json", "media/1/ad_1.jpg", store=None) is None
    assert _download(None, "media/1/ad_1.jpg", store=None) is None

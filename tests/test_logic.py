from datetime import datetime, timedelta, timezone

import pytest

from mb.pipeline.grounding import ground_list, ground_patterns, ground_winners, normalize_ids
from mb.pipeline.nodes import diff_ads
from mb.pipeline.normalize import normalize_ad, normalize_post, pick_page_id
from mb.pipeline.scoring import ad_score, is_proven, score_ads, score_posts, top_ads, top_posts
from mb.sources.apify import ads_input, _split_errors
from mb.sources.budget import Budget, BudgetExceeded
from mb.sources.openrouter import parse_json
from mb.store import Store, clean_handle

NOW = datetime(2026, 12, 17, tzinfo=timezone.utc)


# ---- scoring -------------------------------------------------------------------------
def test_ad_score_rewards_age_and_copies():
    assert ad_score(40, 1) == 40
    assert ad_score(40, 4) == 120  # 40 * (1 + log2 4)
    assert ad_score(10, 8) > ad_score(10, 1)


def test_proven_rule():
    assert is_proven(30, 1) and is_proven(3, 3)
    assert not is_proven(29, 2)


def test_top_ads_caps_per_account():
    ads = [{"account": "A", "is_client": 0, "ad_id": str(i), "score": 100 - i} for i in range(6)]
    ads += [{"account": "B", "is_client": 0, "ad_id": "b", "score": 1}, {"account": "C", "is_client": 1, "ad_id": "c", "score": 999}]
    got = top_ads(ads, 10, per_account=4)
    assert [a["account"] for a in got].count("A") == 4
    assert any(a["account"] == "B" for a in got)
    assert not any(a["is_client"] for a in got)  # the client's own ads are never "competitor winners"


def _post(pid, views, days_old, pinned=0, account="X", kind="reel"):
    return {"post_id": pid, "account": account, "is_client": 0, "kind": kind, "views": views, "likes": 5,
            "is_pinned": pinned, "posted_at": (NOW - timedelta(days=days_old)).isoformat()}


def test_outlier_score_ignores_pinned_and_fresh_posts():
    posts = [_post("a", 1000, 20), _post("b", 1000, 30), _post("c", 1000, 40),
             _post("hit", 10000, 15), _post("pin", 500000, 90, pinned=1), _post("new", 50, 1)]
    score_posts(posts, NOW)
    by = {p["post_id"]: p for p in posts}
    assert by["a"]["typical"] == 1000  # median of 1000,1000,1000,10000 → 1000; pinned + new excluded
    assert by["hit"]["outlier_score"] == 10.0
    assert [p["post_id"] for p in top_posts(posts, 3)][0] == "hit"


def test_image_posts_scored_on_likes():
    posts = [_post(str(i), None, 20 + i, kind="image") | {"likes": 100} for i in range(4)]
    posts.append(_post("big", None, 20, kind="image") | {"likes": 900})
    score_posts(posts, NOW)
    assert posts[-1]["metric"] == "likes" and posts[-1]["outlier_score"] == 9.0


# ---- normalizing ------------------------------------------------------------------------
AD = {"adArchiveID": "123", "collationCount": 4, "isActive": True, "startDate": int((NOW - timedelta(days=45)).timestamp()),
      "endDate": int((NOW + timedelta(days=1)).timestamp()), "pageName": "Brand", "publisherPlatform": ["FACEBOOK", "INSTAGRAM"],
      "snapshot": {"body": {"text": "Flat 40% off"}, "title": "Sale", "ctaText": "Shop now", "displayFormat": "video",
                   "linkUrl": "https://shop.example/x", "videos": [{"videoPreviewImageUrl": "https://img/p.jpg"}], "cards": []}}


def test_normalize_ad():
    row = normalize_ad(AD, 1, "Brand", False, NOW)
    assert row["days_running"] == 45 and row["copies"] == 4 and row["format"] == "VIDEO"
    assert row["thumb_path"] == "https://img/p.jpg" and row["platforms"] == "FACEBOOK,INSTAGRAM"


def test_normalize_ad_stopped_uses_end_date_and_carousel_text():
    ad = {**AD, "isActive": False, "endDate": int((NOW - timedelta(days=5)).timestamp()),
          "snapshot": {"body": None, "cards": [{"body": "Card text", "title": "T", "linkUrl": "https://c"}]}}
    row = normalize_ad(ad, 1, "Brand", False, NOW)
    assert row["days_running"] == 40 and row["body"] == "Card text" and row["link_url"] == "https://c"


def test_normalize_ad_without_id_is_skipped():
    assert normalize_ad({"snapshot": {}}, 1, "B", False, NOW) is None


def test_normalize_post_kinds():
    reel = {"shortCode": "r", "type": "Video", "productType": "clips", "videoPlayCount": 900, "likesCount": -1,
            "latestComments": [{"text": "love it"}, {"text": ""}]}
    row = normalize_post(reel, 1, "B", False)
    assert row["kind"] == "reel" and row["views"] == 900 and row["likes"] is None and '"love it"' in row["top_comments"]
    assert normalize_post({"shortCode": "c", "type": "Sidecar"}, 1, "B", False)["kind"] == "carousel"


def test_pick_page_id_matches_advertiser_not_resellers():
    items = [{"pageName": "Nykaa", "pageID": "1"}, {"pageName": "Nykaa", "pageID": "1"},
             {"pageName": "L'Oréal Paris", "pageID": "2"}]
    assert pick_page_id(items, "nykaa") == ("1", "Nykaa")
    assert pick_page_id(items, "Myntra") is None


def test_ads_input_keyword_vs_url():
    inp, flt = ads_input("Kalyan Silks", 10)
    assert "country=IN" in inp["startUrls"][0]["url"] and "Kalyan+Silks" in inp["startUrls"][0]["url"] and flt
    inp, flt = ads_input("https://www.facebook.com/x", 10)
    assert inp["startUrls"][0]["url"] == "https://www.facebook.com/x" and flt is None


def test_apify_error_items_are_split_out():
    items, errors = _split_errors([{"url": "u", "inputUrl": "u", "error": "no_items", "errorDescription": "Empty"}, {"shortCode": "a"}])
    assert items == [{"shortCode": "a"}] and len(errors) == 1


# ---- grounding ---------------------------------------------------------------------------
VALID = {"ad:1", "post:abc"}


def test_normalize_ids_keeps_only_real_citations():
    assert normalize_ids(["ad:1", "[post:abc]", "ad:999", "made up"], VALID) == ["ad:1", "post:abc"]
    assert normalize_ids("ad: 1", VALID) == ["ad:1"]
    assert normalize_ids(None, VALID) == []


def test_ungrounded_items_are_flagged_and_winners_dropped():
    items, flagged = ground_list([{"based_on": ["ad:1"]}, {"based_on": ["ad:404"]}], "based_on", VALID)
    assert [i["ungrounded"] for i in items] == [False, True] and flagged == 1
    kept, dropped = ground_winners([{"source_id": "ad:1"}, {"source_id": "ad:zzz"}], VALID)
    assert len(kept) == 1 and dropped == 1
    data, n = ground_patterns({"patterns": [{"evidence": []}], "gaps": [{"evidence": ["ad:1"]}]}, VALID)
    assert n == 1 and data["patterns"][0]["ungrounded"] and not data["gaps"][0]["ungrounded"]


# ---- week-over-week diff ----------------------------------------------------------------
def test_diff_ads():
    prev = [{"ad_id": "1", "account": "A", "title": "old", "body": ""}, {"ad_id": "2", "account": "A", "title": "x", "body": ""}]
    cur = [{"ad_id": "2", "account": "A"}, {"ad_id": "3", "account": "A"}]
    d = diff_ads(cur, prev)
    assert d["new_ads"] == ["3"] and [s["ad_id"] for s in d["stopped_ads"]] == ["1"]
    assert d["per_account"] == [{"account": "A", "new": 1, "stopped": 1, "still_running": 1}]


# ---- budget, JSON parsing, store ----------------------------------------------------------
def test_budget_reserves_and_caps():
    b = Budget(1.0)
    got = b.require(0.7)
    assert got == 0.7 and b.remaining == pytest.approx(0.3)
    assert b.require(0.7) == pytest.approx(0.3)  # second call only gets what's left
    with pytest.raises(BudgetExceeded):
        b.require(0.1)
    b.add("apify", "x", 0.2, reserved=0.7)
    assert b.spent_usd == 0.2 and b.remaining == pytest.approx(0.5)


def test_parse_json_handles_fences_and_prose():
    assert parse_json('Sure!\n```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json('{"a": {"b": 2}} trailing') == {"a": {"b": 2}}
    with pytest.raises(ValueError):
        parse_json("no json here")


def test_clean_handle():
    assert clean_handle("@Brand") == "Brand"
    assert clean_handle("https://www.instagram.com/mynykaa/?hl=en") == "mynykaa"


def test_store_roundtrip(tmp_path):
    s = Store(tmp_path / "t.sqlite")
    cid = s.add_client("Acme", "online", "Kochi", "tea", ig_handle="@acme")
    s.set_competitors(cid, [{"name": "Rival", "ig_handle": "https://instagram.com/rival/"}, {"name": " "}])
    assert s.get_client(cid)["ig_handle"] == "acme"
    assert [c["ig_handle"] for c in s.list_competitors(cid)] == ["rival"]
    r1 = s.start_run(cid)
    s.save_analysis(r1, "ideas", [{"title": "é"}])
    assert s.get_analysis(r1, "ideas") == [{"title": "é"}]
    s.update_run(r1, status="done", warnings=["w"])
    r2 = s.start_run(cid)
    assert s.previous_done_run(cid, r2) == r1 and s.get_run(r1)["warnings"] == ["w"]
    s.delete_client(cid)
    assert s.list_runs(cid) == []  # cascades

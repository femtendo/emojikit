import io
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import build_index  # noqa: E402
import caption  # noqa: E402
import common  # noqa: E402
import fetch_catalog  # noqa: E402
import search  # noqa: E402


def test_image_url_plain_and_sequence_codepoints():
    assert common.image_url("1f455", "2764-fe0f", "20240530") == \
        "https://www.gstatic.com/android/keyboard/emojikitchen/20240530/u1f455/u1f455_u2764-ufe0f.png"
    assert common.image_url("2615", "2615", "20201001").endswith("/20201001/u2615/u2615_u2615.png")


def test_display_name():
    assert common.display_name("wastebasket-drooling_face") == "wastebasket + drooling face"


def test_build_hints_numbers_tiles_from_one():
    hints = common.build_hints([{"n": "cat-heart"}, {"n": "sun-cloud"}])
    assert hints == "1=cat + heart; 2=sun + cloud"


def reply(*items):
    return json.dumps([{"n": n, "d": d, "t": t} for n, d, t in items])


def test_parse_response_valid_and_fenced():
    text = "```json\n" + reply((1, "a cat", ["cute"]), (2, "a sun", ["nature"])) + "\n```"
    assert common.parse_response(text, 2) == {1: ("a cat", ["cute"]), 2: ("a sun", ["nature"])}


@pytest.mark.parametrize("text", [
    "not json",
    reply((1, "only one", ["cute"])),                       # tile 2 missing
    reply((1, "a", ["cute"]), (1, "dup", ["cute"])),         # duplicate number, tile 2 missing
    reply((1, "a", ["cute"]), (2, "", ["cute"])),            # empty description
    reply((1, "a", ["cute"]), (3, "c", ["cute"])),           # number outside range
    '{"n":1}',                                               # not a list
])
def test_parse_response_rejects_unusable(text):
    assert common.parse_response(text, 2) is None


def test_parse_response_drops_unknown_tags_and_duplicates():
    out = common.parse_response(reply((1, "a", ["Cute", "cute", "bogus"]), (2, "b", "cute")), 2)
    assert out[1] == ("a", ["cute"])
    assert out[2] == ("b", [])


def test_make_sheet_size_and_png():
    from PIL import Image
    imgs = [Image.new("RGBA", (534, 534), (255, 0, 0, 255)) for _ in range(9)]
    im = Image.open(io.BytesIO(common.make_sheet(imgs)))
    assert im.size == (768, 768)
    assert Image.open(io.BytesIO(common.make_sheet(imgs[:1]))).size == (512, 512)


def meta(entries):
    return {"data": {"x": {"combinations": {"y": entries}}}}


def combo(a, b, date, latest=True, url=None):
    return {"leftEmojiCodepoint": a, "rightEmojiCodepoint": b, "date": date, "isLatest": latest,
            "alt": f"{a}-{b}", "gStaticUrl": url or common.image_url(a, b, date)}


def test_build_rows_dedupes_both_directions_and_keeps_latest_only():
    rows = fetch_catalog.build_rows(meta([
        combo("1f600", "1f431", "20240101"),
        combo("1f431", "1f600", "20240101"),        # same pair, other direction
        combo("1f600", "1f431", "20200101", latest=False),
        combo("2615", "2615", "20201001"),
    ]))
    assert [r["k"] for r in rows] == ["1f431_1f600", "2615_2615"]
    assert all("u" not in r for r in rows)


def test_build_rows_keeps_explicit_url_when_pattern_differs():
    rows = fetch_catalog.build_rows(meta([combo("1f600", "1f431", "20240101", url="https://example.invalid/x.png")]))
    assert rows[0]["u"] == "https://example.invalid/x.png"


def entries(n):
    return [{"k": f"k{i}", "a": "1f600", "b": "1f431", "dt": "20240101", "n": f"face-cat{i}"} for i in range(n)]


def test_caption_group_maps_tile_numbers_to_the_right_combo(monkeypatch):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGBA", (64, 64)).save(buf, "PNG")
    monkeypatch.setattr(caption, "http_get", lambda url: buf.getvalue())
    seen = {}

    def fake_call(cfg, sheet, prompt):
        seen["prompt"] = prompt
        # answer out of order on purpose: mapping must follow the tile number, not list position
        return reply((3, "third", ["cute"]), (1, "first", ["cozy"]), (2, "second", [])), 0.5

    monkeypatch.setattr(caption, "call_model", fake_call)
    records, cost = caption.caption_group(object(), entries(3))
    assert [(r["k"], r["d"]) for r in records] == [("k0", "first"), ("k1", "second"), ("k2", "third")]
    assert cost == 0.5
    assert "1=face + cat0" in seen["prompt"] and "3=face + cat2" in seen["prompt"]


def test_caption_group_retries_then_gives_up(monkeypatch):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGBA", (64, 64)).save(buf, "PNG")
    monkeypatch.setattr(caption, "http_get", lambda url: buf.getvalue())
    calls = []
    monkeypatch.setattr(caption, "call_model", lambda c, s, p: (calls.append(1) or "garbage", 0.1))
    records, cost = caption.caption_group(object(), entries(2))
    assert records == [] and len(calls) == caption.RETRIES + 1
    assert cost == pytest.approx(0.1 * (caption.RETRIES + 1))


def test_caption_group_skips_sheet_when_an_image_cannot_be_fetched(monkeypatch):
    def broken(url):
        raise ConnectionResetError("connection closed")

    monkeypatch.setattr(caption, "http_get", broken)
    monkeypatch.setattr(caption, "call_model", lambda *a: pytest.fail("model must not be called"))
    assert caption.caption_group(object(), entries(2)) == ([], 0.0)


def test_caption_group_drops_a_missing_image_and_captions_the_rest(monkeypatch):
    import urllib.error
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGBA", (64, 64)).save(buf, "PNG")

    calls = {"n": 0}

    def get_with_one_404(url):
        calls["n"] += 1
        if calls["n"] == 2:  # the second combo's image does not exist
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
        return buf.getvalue()

    monkeypatch.setattr(caption, "http_get", get_with_one_404)
    seen = {}
    monkeypatch.setattr(caption, "call_model", lambda c, s, p: (seen.update(prompt=p) or reply((1, "first", ["cute"]), (2, "third", [])), 0.2))
    gone = []
    records, cost = caption.caption_group(object(), entries(3), gone)
    assert gone == ["k1"]
    assert [(r["k"], r["d"]) for r in records] == [("k0", "first"), ("k2", "third")]
    assert "2=face + cat2" in seen["prompt"]  # tiles are renumbered without the gap


def test_http_get_does_not_retry_a_404(monkeypatch):
    import urllib.error
    import urllib.request
    calls = []

    def missing(req, timeout=None):
        calls.append(1)
        raise urllib.error.HTTPError(req.full_url, 404, "Not Found", {}, None)

    monkeypatch.setattr(urllib.request, "urlopen", missing)
    with pytest.raises(urllib.error.HTTPError):
        common.http_get("https://example.invalid/x.png")
    assert len(calls) == 1


def test_read_done_counts_gone_keys_as_done(tmp_path):
    cap, gone = tmp_path / "c.jsonl", tmp_path / "g.jsonl"
    cap.write_text(json.dumps({"k": "a", "d": "x", "t": [], "cost": 0.1}) + "\n", encoding="utf-8")
    gone.write_text(json.dumps({"k": "z"}) + "\n", encoding="utf-8")
    assert caption.read_done(str(cap), str(gone))[0] == {"a", "z"}


def test_http_get_retries_then_succeeds(monkeypatch):
    import urllib.request

    calls = []

    class Resp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b"ok"

    def flaky(req, timeout=None):
        calls.append(1)
        if len(calls) < 3:
            raise ConnectionResetError("reset")
        return Resp()

    monkeypatch.setattr(urllib.request, "urlopen", flaky)
    monkeypatch.setattr("time.sleep", lambda s: None)
    assert common.http_get("https://example.invalid/x.png") == b"ok" and len(calls) == 3


def test_read_done_resumes_and_sums_cost(tmp_path):
    p = tmp_path / "c.jsonl"
    p.write_text(json.dumps({"k": "a", "d": "x", "t": [], "cost": 0.25}) + "\n" +
                 json.dumps({"k": "b", "d": "y", "t": [], "cost": 0.25}) + "\n\n", encoding="utf-8")
    done, spent = caption.read_done(str(p))
    assert done == {"a", "b"} and spent == pytest.approx(0.5)
    assert caption.read_done(str(tmp_path / "missing.jsonl")) == (set(), 0.0)


def test_merge_leaves_out_uncaptioned_rows():
    cat = entries(3)
    rows, missing = build_index.merge(cat, {"k0": {"d": "x", "t": ["cute"]}, "k2": {"d": "z", "t": []}})
    assert [r["k"] for r in rows] == ["k0", "k2"] and missing == 1
    assert rows[0]["d"] == "x" and "cost" not in rows[0]


INDEX = [
    {"k": "1", "a": "1f431", "b": "2764", "dt": "20240101", "n": "cat-red_heart", "d": "orange cat holding a red heart", "t": ["cute", "love"]},
    {"k": "2", "a": "1f4bb", "b": "2615", "dt": "20240101", "n": "laptop-hot_beverage", "d": "laptop with a steaming coffee cup", "t": ["cozy", "techy"]},
    {"k": "3", "a": "1f480", "b": "1f98b", "dt": "20240101", "n": "skull-butterfly", "d": "skull with fairy wings and a wand", "t": ["spooky", "magic"]},
]


def test_search_ranks_by_distinct_words_matched():
    out = search.search(INDEX, "cozy coffee laptop")
    assert out[0]["k"] == "2"


def test_search_ranks_content_matches_above_tag_only_matches():
    rows = [
        {"k": "0001", "a": "1", "b": "2", "dt": "d", "n": "x-y", "d": "plain square", "t": ["cozy"]},   # lowest key, tag only
        {"k": "9999", "a": "3", "b": "4", "dt": "d", "n": "mug-z", "d": "cozy mug with steam", "t": []},
    ]
    assert [r["k"] for r in search.search(rows, "cozy")] == ["9999", "0001"]
    assert [r["k"] for r in search.search(rows, "cozy", require_content=True)] == ["9999"]


def test_search_ties_prefer_priority_groups_then_not_codepoint_order():
    base = {"dt": "d", "n": "n", "d": "cat", "t": []}
    rows = [{**base, "k": "a1", "a": "1", "b": "2"}, {**base, "k": "b2", "a": "3", "b": "4", "c": ["animal", "food"]},
            {**base, "k": "c3", "a": "5", "b": "6", "c": ["heart"]}]
    assert [r["k"] for r in search.search(rows, "cat")][:2] == ["b2", "c3"]
    assert [r["k"] for r in search.search(rows, "cat", group="heart")] == ["c3"]


def test_emoji_groups_from_google_categories():
    assert common.emoji_groups({"category": "animals & nature", "subcategory": "animal-mammal", "alt": "cat"}) == {"animal"}
    assert common.emoji_groups({"category": "objects", "subcategory": "computer", "alt": "laptop"}) == {"tech"}
    assert common.emoji_groups({"category": "smileys & emotion", "subcategory": "heart", "alt": "red_heart"}) == {"heart"}
    assert common.emoji_groups({"category": "food & drink", "subcategory": "drink", "alt": "coffee"}) == {"food"}
    assert common.emoji_groups({"category": "objects", "subcategory": "tool", "alt": "hammer"}) == set()
    assert common.emoji_groups({}) == set()


def test_catalog_rows_carry_groups_from_both_emoji():
    m = {"data": {"1f431": {"category": "animals & nature", "subcategory": "animal-mammal", "alt": "cat",
                            "combinations": {"x": [combo("1f431", "2764-fe0f", "20240101")]}},
                  "2764-fe0f": {"category": "smileys & emotion", "subcategory": "heart", "alt": "red heart", "combinations": {}}}}
    assert fetch_catalog.build_rows(m)[0]["c"] == ["animal", "heart"]


def test_search_filters_and_empty_results():
    assert [r["k"] for r in search.search(INDEX, tag="spooky")] == ["3"]
    assert [r["k"] for r in search.search(INDEX, name="cat")] == ["1"]
    assert search.search(INDEX, "zzzz") == []


def test_search_matches_plurals_and_url_is_rebuilt():
    assert search.search(INDEX, "hearts")[0]["k"] == "1"
    assert search.url_of(INDEX[0]).endswith("/20240101/u1f431/u1f431_u2764.png")


def test_brandkit_picks_never_share_a_source_emoji():
    import brandkit
    rows = INDEX + [{"k": "4", "a": "1f431", "b": "1f4a4", "dt": "20240101", "n": "cat-zzz", "d": "sleepy cat", "t": ["cozy"]}]
    picks = brandkit.pick(rows, "cat cozy laptop", 3)
    used = [cp for r in picks for cp in (r["a"], r["b"])]
    assert len(used) == len(set(used))


def test_brandkit_skips_lettering_tiles():
    import brandkit
    rows = [
        {"k": "x", "a": "1", "b": "2", "dt": "20240101", "n": "new-house", "d": "White NEW text above a house icon", "t": ["cozy"]},
        {"k": "y", "a": "3", "b": "4", "dt": "20240101", "n": "cat-house", "d": "Cat sleeping inside a small house", "t": ["cozy"]},
    ]
    assert [r["k"] for r in brandkit.pick(rows, "cozy house", 2)] == ["y"]
    shouted = [{"k": "z", "a": "5", "b": "6", "dt": "20240101", "n": "book-cool", "d": "Open book with blue COOL cover", "t": ["cozy"]}]
    assert brandkit.pick(shouted, "cozy book", 1) == []


def test_brandkit_snippets():
    import brandkit
    items = brandkit.plan(brandkit.pick(INDEX, "cozy magic cat", 3))
    md = brandkit.as_markdown(items, "Demo")
    assert md.startswith('<p align="center"><img src="https://www.gstatic.com/') and "## <img" in md
    assert brandkit.as_html(items).startswith('<link rel="icon"')
    assert brandkit.as_markdown([], "x") == ""


def index_rows(n):
    return [{"k": f"k{i}", "a": "1f600", "b": "1f431", "dt": "20240101", "n": f"face-cat{i}", "d": f"Grinning cat number {i} on a mat", "t": ["cute"]}
            for i in range(n)]


def test_review_rows_come_from_the_index_and_mark_reviewed_ones():
    import review_page
    idx = index_rows(2)
    idx[1]["u"], idx[1]["v"] = "https://example.invalid/z.png", 1
    rows = review_page.build_rows(idx)
    assert rows[0][:7] == ["k0", "1f600", "1f431", "20240101", "face-cat0", "Grinning cat number 0 on a mat", ["cute"]]
    assert rows[0][7] == "" and rows[0][11] == 0
    assert rows[1][7] == "https://example.invalid/z.png" and rows[1][11] == 1
    assert len(rows[0]) == 14 and rows[0][12] == [] and rows[0][13] == []
    other = review_page.build_rows(idx, [("second look", {"k0": "A cat.", "k1": idx[1]["d"]})])
    assert other[0][12] == [["second look", "A cat."]] and other[1][12] == []  # identical text is not offered


def test_review_static_page_is_built_from_an_index_file(tmp_path):
    import argparse
    import gzip
    import review_page
    path = tmp_path / "i.jsonl.gz"
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.writelines(json.dumps(r) + "\n" for r in index_rows(2))
    review_page.write_static(argparse.Namespace(index=str(path), out=str(tmp_path / "out")))
    assert '<script src="data.js"></script>' in (tmp_path / "out" / "index.html").read_text(encoding="utf-8")
    assert (tmp_path / "out" / "data.js").read_text(encoding="utf-8").startswith('window.DATA=[["k0"')


def test_reviews_confirm_or_correct_rows_and_survive_validation(tmp_path):
    rows = [{"k": "a", "d": "old"}, {"k": "b", "d": "keep"}, {"k": "c", "d": "other"}]
    p = tmp_path / "r.jsonl"
    p.write_text('{"k":"a","d":" New text. "}'+chr(10)*2+'{"k":"b","ok":true}'+chr(10)+'{"k":"zzz","ok":true}'+chr(10), encoding="utf-8")
    fixed, confirmed, unknown = build_index.apply_reviews(rows, build_index.read_reviews(str(p)))
    assert (fixed, confirmed, unknown) == (1, 1, ["zzz"])
    assert rows[0] == {"k": "a", "d": "New text.", "v": 1} and rows[1]["v"] == 1 and "v" not in rows[2]
    assert build_index.read_reviews(str(tmp_path / "missing.jsonl")) == {}


@pytest.mark.parametrize("line", ['not json', '{"d":"no key"}', '{"k":"a"}', '{"k":"a","d":""}', '{"k":"a","ok":true,"d":"x"}',
                                  '{"k":"a","d":"' + "word " * 25 + '"}'])
def test_reviews_reject_malformed_lines(tmp_path, line):
    p = tmp_path / "r.jsonl"
    p.write_text(line + chr(10), encoding="utf-8")
    with pytest.raises(ValueError):
        build_index.read_reviews(str(p))


def test_shipped_reviews_apply_to_the_shipped_index():
    root = os.path.join(os.path.dirname(__file__), "..", "data")
    reviews = build_index.read_reviews(os.path.join(root, "reviews.jsonl"))
    keys = {r["k"] for r in search.load_index(os.path.join(root, "index.jsonl.gz")) if r.get("v")}
    assert reviews and set(reviews) == keys


def test_search_index_round_trip(tmp_path):
    import gzip
    p = tmp_path / "i.jsonl.gz"
    with gzip.open(p, "wt", encoding="utf-8") as f:
        for r in INDEX:
            f.write(json.dumps(r) + "\n")
    assert len(search.load_index(str(p))) == 3


def test_risk_flags_separate_unreliable_text_from_category_mismatch():
    import risk
    assert risk.flags("cat-heart", "Orange cat holding a red heart.", ["cute"], ["animal", "heart"]) == []
    assert "vague" in risk.flags("cat-heart", "A mix of two emoji.", ["cute"])
    assert "unrelated" in risk.flags("cat-heart", "Blue square with dots.", ["cute"])
    assert "duplicate" in risk.flags("cat-heart", "Orange cat holding a red heart.", ["cute"], duplicates=9)
    assert "cat:food" in risk.flags("cat-heart", "Grey cat holding a red heart.", ["food"])  # nothing edible
    assert "cat:food" not in risk.flags("cat-pizza", "Cat on a pizza.", ["food"], ["animal", "food"])
    assert "cat:food" not in risk.flags("cat-heart", "Cat eating a cookie.", ["food"])  # description vouches
    assert "cat:food" not in risk.flags("cat-heart", "Orange cat holding a red heart.", ["cute", "food"])  # only first tag counts


def test_risk_score_weights_and_learned_signatures():
    import risk
    assert risk.score(["vague", "cat:food"]) == 1 and risk.score(["duplicate", "missing"]) == 7
    pairs = [("hankey-mountain", f"Poop climbing rock {i}") for i in range(10)]
    sigs = risk.signatures(pairs, max_global=1)
    assert "poop" in sigs["hankey"]
    assert risk.missing_sources("hankey-mountain", risk.words("A tall cliff"), sigs)[0] == "hankey"
    assert risk.missing_sources("hankey-mountain", risk.words("Poop on a cliff"), sigs) == []


def test_collections_add_community_tags_and_validate(tmp_path):
    rows = [{"k": "a", "d": "x"}, {"k": "b", "d": "y"}]
    p = tmp_path / "c.jsonl"
    p.write_text(chr(10).join(['{"k":"a","tag":"coffee-shop"}', '{"k":"a","tag":"cozy"}', '{"k":"a","tag":"cozy"}', '{"k":"zzz","tag":"cozy"}']) + chr(10), encoding="utf-8")
    cols = build_index.read_collections(str(p))
    tagged, lost = build_index.apply_collections(rows, cols)
    assert rows[0]["x"] == ["coffee-shop", "cozy"] and "x" not in rows[1] and (tagged, lost) == (1, ["zzz"])
    assert build_index.read_collections(str(tmp_path / "nope.jsonl")) == {}


@pytest.mark.parametrize("line", ['{"k":"a","tag":"Cozy"}', '{"k":"a","tag":"two words"}', '{"k":"a","tag":"-x"}', '{"k":"a","tag":"x--y"}',
                                  '{"k":"a","tag":"' + "a" * 25 + '"}', '{"k":"a"}', "oops"])
def test_collections_reject_bad_tag_names(tmp_path, line):
    p = tmp_path / "c.jsonl"
    p.write_text(line + chr(10), encoding="utf-8")
    with pytest.raises(ValueError):
        build_index.read_collections(str(p))


def test_search_finds_community_tags_by_word_and_by_tag_filter():
    rows = [{"k": "1", "a": "1", "b": "2", "dt": "20240101", "n": "cat-mat", "d": "Cat on a mat.", "t": ["cute"], "x": ["coffee-shop"]},
            {"k": "2", "a": "3", "b": "4", "dt": "20240101", "n": "dog-bone", "d": "Dog with a bone.", "t": ["cute"]}]
    assert [r["k"] for r in search.search(rows, "coffee")] == ["1"]
    assert [r["k"] for r in search.search(rows, tag="coffee-shop")] == ["1"]
    assert [r["k"] for r in search.search(rows, tag="cute")] == ["1", "2"] or len(search.search(rows, tag="cute")) == 2


def test_hints_carry_notes_only_for_listed_emoji():
    plain = common.build_hints([{"n": "cat-heart"}])
    noted = common.build_hints([{"n": "mirror_ball-camera"}, {"n": "cat-heart"}])
    assert plain == "1=cat + heart" and "[mirror ball = a disco dancer" in noted and noted.endswith("2=cat + heart")


def test_prompt_describes_what_is_drawn_and_takes_hints():
    assert "what is actually drawn" in common.PROMPT and "{hints}" in common.PROMPT


def test_review_page_can_be_limited_to_listed_keys(tmp_path):
    import argparse
    import gzip
    import review_page
    path, keys = tmp_path / "i.jsonl.gz", tmp_path / "k.txt"
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.writelines(json.dumps(r) + chr(10) for r in index_rows(3))
    keys.write_text("k1" + chr(10), encoding="utf-8")
    review_page.write_static(argparse.Namespace(index=str(path), out=str(tmp_path / "o"), only=str(keys)))
    data = (tmp_path / "o" / "data.js").read_text(encoding="utf-8")
    assert '"k1"' in data and '"k0"' not in data and '"k2"' not in data


def test_review_server_saves_marks_to_a_file_and_returns_the_latest(tmp_path):
    import threading
    import urllib.request
    from http.server import ThreadingHTTPServer
    import review_page
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "index.html").write_text("hi", encoding="utf-8")
    save = tmp_path / "v.jsonl"
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), review_page.make_handler(str(tmp_path / "out"), str(save)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    try:
        for rec in ({"k": "a", "s": "ok"}, {"k": "b", "s": "bad", "d": "a fix"}, {"k": "a", "s": ""}):
            urllib.request.urlopen(urllib.request.Request(base + "/verdict", data=json.dumps(rec).encode(), method="POST")).read()
        assert json.load(urllib.request.urlopen(base + "/verdicts")) == {"b": {"s": "bad", "d": "a fix"}}
        assert urllib.request.urlopen(base + "/index.html").read() == b"hi"
        assert len(save.read_text(encoding="utf-8").splitlines()) == 3
    finally:
        httpd.shutdown()


def test_name_expression_swaps_a_generic_word_for_the_emoji_name():
    f = common.name_expression
    assert f("shovel-confused", "Blue shovel with a sad face on the blade.") == "Blue shovel with a confused face on the blade."
    assert f("drum-unamused", "Drum with a sad face.") == "Drum with an unamused face."
    assert f("cat-anguished", "Cat with anguished face.") == "Cat with anguished face."            # already named
    assert f("shovel-hushed", "Blue shovel with a sad face.") == "Blue shovel with a sad face."     # not a listed expression
    assert f("anguished-confused", "A sad face.") == "A sad face."                                    # two expressions: ambiguous
    assert f("cup-fearful", "Cup with sad tapioca pearls.") == "Cup with sad tapioca pearls."         # only swaps face/expression wording
    assert f("cup-fearful", "Cup with a scared facial expression.") == "Cup with a fearful facial expression."
    assert f("fearful-cup", "Scared face inside a cup.") == "Fearful face inside a cup."  # keeps a capital at the start


def test_merge_applies_the_expression_rule():
    rows, _ = build_index.merge([{"k": "k", "a": "1", "b": "2", "dt": "20240101", "n": "tooth-confused"}],
                                {"k": {"d": "White tooth with sad face.", "t": ["cute"]}})
    assert rows[0]["d"] == "White tooth with confused face."

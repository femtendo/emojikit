"""Build a review page from the shipped index: every combo with its picture, source emoji names and
description, right/wrong buttons, a risk-ordered "high risk" list, and favourites.

usage: python scripts/review_page.py [--index data/index.jsonl.gz] [--out review] [--alt "second look=path.jsonl" ...]
                                      [--only keys.txt]
Then open review/index.html in a browser. Nothing is sent anywhere: marks are kept in the browser, and
"export reviews" downloads them as lines for data/reviews.jsonl, and "export collections" downloads
groupings (a tag and the combos in it) as lines for data/collections.jsonl (see CONTRIBUTING.md).

--alt LABEL=PATH (repeatable) shows another description of the same combo, from a JSON-lines file of
{"k": key, "d": text} such as a second captioning run, with a button to adopt it as the fix.
"""
import argparse
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import risk  # noqa: E402

TEMPLATE = os.path.join(HERE, "review.html")
DEFAULT_INDEX = os.path.join(HERE, "..", "data", "index.jsonl.gz")


def load_index(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def read_alt(path):
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rec = json.loads(line)
                out[rec["k"]] = rec["d"]
    return out


def build_rows(index_rows, alts=()):
    """Compact rows [k, a, b, dt, n, description, tags, explicit url or "", groups, risk flags, risk score,
    1 if a person already reviewed it, [[label, other description], ...], community tags]. Flags are computed from the index alone (see risk.py)."""
    dup = risk.duplicate_counts(r["d"] for r in index_rows)
    sigs = risk.signatures((r["n"], r["d"]) for r in index_rows)
    rows = []
    for r in index_rows:
        other = [[label, texts[r["k"]]] for label, texts in alts if r["k"] in texts and texts[r["k"]] != r["d"]]
        groups = r.get("c", [])
        fl = risk.flags(r["n"], r["d"], r["t"], groups, dup[r["d"].lower().strip(" .")], sigs)
        rows.append([r["k"], r["a"], r["b"], r["dt"], r["n"], r["d"], r["t"], r.get("u", ""), groups, fl,
                     risk.score(fl), 1 if r.get("v") else 0, other, r.get("x", [])])
    return rows


def write_static(args):
    only = getattr(args, "only", None)
    alts = []
    for spec in getattr(args, "alt", []):
        label, _, path = spec.partition("=")
        alts.append((label, read_alt(path)))
    index = load_index(args.index)
    if only:
        with open(only, encoding="utf-8") as f:
            wanted = {line.strip() for line in f if line.strip()}
        index = [r for r in index if r["k"] in wanted]
    rows = build_rows(index, alts)
    os.makedirs(args.out, exist_ok=True)
    with open(TEMPLATE, encoding="utf-8") as f:
        html = f.read()
    with open(os.path.join(args.out, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    with open(os.path.join(args.out, "data.js"), "w", encoding="utf-8") as f:
        f.write("window.DATA=" + json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print(f"{len(rows)} combos written to {args.out}/index.html")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", default=DEFAULT_INDEX)
    ap.add_argument("--out", default="review")
    ap.add_argument("--only", metavar="FILE", help="only these combos: a text file with one key per line")
    ap.add_argument("--alt", action="append", default=[], metavar="LABEL=PATH", help="another description to show and adopt")
    write_static(ap.parse_args())


if __name__ == "__main__":
    main()

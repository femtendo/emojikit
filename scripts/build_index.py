"""Merge the catalog with the captions into the compressed index the search tool reads.

usage: python scripts/build_index.py [--catalog work/catalog.jsonl] [--captions work/captions.jsonl]
                                     [--reviews data/reviews.jsonl] [--out data/index.jsonl.gz]
Rows without a caption are left out and counted, so the index never holds an empty description.

data/reviews.jsonl holds human checks, one JSON object per line: {"k": key, "ok": true} confirms the
model's description, {"k": key, "d": "text"} replaces it. Either way the row gets "v": 1 (reviewed).
The file survives a regenerate: the same fixes are applied on top of new model text.

data/collections.jsonl holds community tags, one {"k": key, "tag": name} per line. A tag can be an existing
mood (cozy) or a new one (coffee-shop); the row gets "x": [names], and search finds it by `--tag` or as a word.
"""
import argparse
import gzip
import json
import os
import re
import sys


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import name_expression  # noqa: E402


def merge(catalog, captions):
    """catalog: iterable of rows; captions: {key: {"d":..., "t":[...]}}. Returns (rows, missing_count)."""
    rows, missing = [], 0
    for e in catalog:
        c = captions.get(e["k"])
        if not c:
            missing += 1
            continue
        row = {k: e[k] for k in ("k", "a", "b", "dt", "n") + tuple(x for x in ("u", "c") if x in e)}
        row["d"], row["t"] = name_expression(e["n"], c["d"]), c["t"]
        rows.append(row)
    return rows, missing


MAX_REVIEW_WORDS = 20


def read_reviews(path):
    """{key: {"ok": True} or {"d": text}}. Raises ValueError with the line number on a malformed line."""
    out = {}
    if not path or not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                key = rec["k"]
            except (ValueError, KeyError, TypeError):
                raise ValueError(f"{path} line {n}: not a JSON object with a key")
            text = rec.get("d")
            if rec.get("ok") is True and text is None:
                out[key] = {"ok": True}
            elif "ok" not in rec and isinstance(text, str) and text.strip() and "\n" not in text and len(text.split()) <= MAX_REVIEW_WORDS:
                out[key] = {"d": text.strip()}
            else:
                raise ValueError(f"{path} line {n}: need \"ok\": true, or \"d\" as one line of at most {MAX_REVIEW_WORDS} words")
    return out


def apply_reviews(rows, reviews):
    """Returns (corrected_count, confirmed_count, unknown_keys). Mutates rows."""
    by_key = {r["k"]: r for r in rows}
    fixed = confirmed = 0
    for k, rev in reviews.items():
        row = by_key.get(k)
        if row is None:
            continue
        row["v"] = 1
        if "d" in rev:
            row["d"] = rev["d"]
            fixed += 1
        else:
            confirmed += 1
    return fixed, confirmed, [k for k in reviews if k not in by_key]


TAG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MAX_TAG = 24


def read_collections(path):
    """{key: sorted tag names}. Raises ValueError with the line number on a malformed line."""
    out = {}
    if not path or not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                key, tag = rec["k"], rec["tag"]
            except (ValueError, KeyError, TypeError):
                raise ValueError(f"{path} line {n}: need an object with \"k\" and \"tag\"")
            if not isinstance(tag, str) or len(tag) > MAX_TAG or not TAG_RE.match(tag):
                raise ValueError(f"{path} line {n}: tag must be lowercase letters, digits and single hyphens, at most {MAX_TAG} characters")
            out.setdefault(key, set()).add(tag)
    return {k: sorted(v) for k, v in out.items()}


def apply_collections(rows, collections):
    """Adds "x" (community tags) to rows. Returns (rows tagged, keys not in the index)."""
    by_key = {r["k"]: r for r in rows}
    for k, tags in collections.items():
        if k in by_key:
            by_key[k]["x"] = tags
    return sum(1 for k in collections if k in by_key), [k for k in collections if k not in by_key]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog", default="work/catalog.jsonl")
    ap.add_argument("--captions", default="work/captions.jsonl")
    ap.add_argument("--gone", default="work/gone.jsonl", help="combos whose image does not exist")
    ap.add_argument("--reviews", default="data/reviews.jsonl", help="human confirmations and corrections")
    ap.add_argument("--collections", default="data/collections.jsonl", help="community tags")
    ap.add_argument("--out", default="data/index.jsonl.gz")
    args = ap.parse_args()
    with open(args.catalog, encoding="utf-8") as f:
        catalog = [json.loads(line) for line in f if line.strip()]
    captions = {}
    with open(args.captions, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                captions[r["k"]] = r
    gone = set()
    if os.path.exists(args.gone):
        with open(args.gone, encoding="utf-8") as f:
            gone = {json.loads(line)["k"] for line in f if line.strip()}
    rows, missing = merge([e for e in catalog if e["k"] not in gone], captions)
    fixed, confirmed, unknown = apply_reviews(rows, read_reviews(args.reviews))
    if unknown:
        print(f"warning: {len(unknown)} review keys are not in the index (first: {unknown[0]})")
    tagged, lost = apply_collections(rows, read_collections(args.collections))
    if lost:
        print(f"warning: {len(lost)} collection keys are not in the index (first: {lost[0]})")
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with gzip.open(args.out, "wt", encoding="utf-8", compresslevel=9) as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"{len(rows)} combos indexed, {len(gone)} left out (image not hosted), {missing} without a caption "
          f"(rerun caption.py), {fixed} corrected and {confirmed} confirmed by review, {tagged} with community tags, size {os.path.getsize(args.out) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()

"""Download the public Emoji Kitchen combination metadata and write one row per unique pair.

Each row keeps only the newest design of a pair:
  {"k": "<sorted codepoints>", "a": left, "b": right, "dt": "<design date>", "n": "<left>-<right> names"}
The image URL is rebuilt from a, b and dt; rows whose real URL does not match that pattern
also carry an explicit "u".

usage: python scripts/fetch_catalog.py [--source PATH_OR_URL] [--out work/catalog.jsonl]
"""
import argparse
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import USER_AGENT, emoji_groups, image_url  # noqa: E402

DEFAULT_SOURCE = "https://raw.githubusercontent.com/xsalazar/emoji-kitchen-backend/main/app/metadata.json"


def load(source):
    if source.startswith("http"):
        req = urllib.request.Request(source, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=300) as resp:
            return json.load(resp)
    with open(source, encoding="utf-8") as f:
        return json.load(f)


def build_rows(meta):
    groups = {cp: emoji_groups(e) for cp, e in meta["data"].items()}
    pairs = {}
    for entry in meta["data"].values():
        for variants in entry["combinations"].values():
            for c in variants:
                if not c.get("isLatest"):
                    continue
                a, b = c["leftEmojiCodepoint"], c["rightEmojiCodepoint"]
                key = "_".join(sorted((a, b)))
                if key in pairs:
                    continue
                row = {"k": key, "a": a, "b": b, "dt": c["date"], "n": c["alt"]}
                g = sorted(groups.get(a, set()) | groups.get(b, set()))
                if g:
                    row["c"] = g
                if image_url(a, b, c["date"]) != c["gStaticUrl"]:
                    row["u"] = c["gStaticUrl"]
                pairs[key] = row
    return sorted(pairs.values(), key=lambda r: r["k"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default=DEFAULT_SOURCE, help="URL or local path of metadata.json")
    ap.add_argument("--out", default="work/catalog.jsonl")
    args = ap.parse_args()
    rows = build_rows(load(args.source))
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    odd = sum(1 for r in rows if "u" in r)
    print(f"{len(rows)} unique pairs written to {args.out} ({odd} with explicit URLs)")


if __name__ == "__main__":
    main()

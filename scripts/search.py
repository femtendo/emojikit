"""Search the combo index by words in the description, mood tags, or the source emoji names.

usage: python scripts/search.py "cozy coffee" [--tag cozy] [--name cat] [--limit 10] [--json | --md]
Prints one result per line: key, source emoji, tags, description, image URL.
"""
import argparse
import gzip
import json
import os
import re
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import GROUPS, display_name, image_url  # noqa: E402

DEFAULT_INDEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "index.jsonl.gz")


def load_index(path=DEFAULT_INDEX):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def words(text):
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"[a-z0-9]+", text.lower())}


def url_of(row):
    return row.get("u") or image_url(row["a"], row["b"], row["dt"])


def score(row, tokens):
    """(score, matched_content). Rows matching more distinct query words rank first; a word found in the
    description or the source names counts for more than one that only matches a mood tag. Score 0 = no match."""
    desc, name, tags = words(row["d"]), words(row["n"]), set(row["t"])
    community = words(" ".join(row.get("x", [])).replace("-", " "))
    matched, weight, content = 0, 0.0, False
    for tok in tokens:
        w = 0.0
        if tok in desc:
            w, content = max(w, 3), True
        if tok in name:
            w, content = max(w, 2.5), True
        if tok in community:  # a person put the combo in this group on purpose
            w, content = max(w, 3), True
        if tok in tags:
            w = max(w, 1)
        if w:
            matched += 1
            weight += w
    return (matched * 10 + weight if matched else 0), content


def tiebreak(row):
    """Among equal scores: combos from more priority groups first, then a stable pseudo-random order
    (so results do not all come from the lowest codepoints)."""
    return (-len(row.get("c", [])), zlib.crc32(row["k"].encode()))


def search(rows, query="", tag=None, name=None, group=None, limit=10, require_content=False):
    """require_content: when the query has words, skip rows that only match through a mood tag."""
    tokens = sorted(words(query))
    hits = []
    for r in rows:
        if tag and tag.lower() not in r["t"] and tag.lower() not in r.get("x", []):
            continue
        if name and name.lower() not in r["n"].lower():
            continue
        if group and group.lower() not in r.get("c", []):
            continue
        s, content = score(r, tokens) if tokens else (1, True)
        if s and (content or not require_content):
            hits.append((s, r))
    hits.sort(key=lambda h: (-h[0],) + tiebreak(h[1]))
    return [r for _, r in hits[:limit]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query", nargs="?", default="")
    ap.add_argument("--tag", help="require this mood tag or community tag (see --tags)")
    ap.add_argument("--tags", action="store_true", help="list community tags and how many combos each holds")
    ap.add_argument("--name", help="require this text in the source emoji names, e.g. cat")
    ap.add_argument("--group", choices=GROUPS, help="require a combo with an emoji from this group")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--index", default=DEFAULT_INDEX)
    fmt = ap.add_mutually_exclusive_group()
    fmt.add_argument("--json", action="store_true")
    fmt.add_argument("--md", action="store_true", help="print a ready-to-paste markdown image per result")
    args = ap.parse_args()
    if args.tags:
        counts = {}
        for r in load_index(args.index):
            for t in r.get("x", []):
                counts[t] = counts.get(t, 0) + 1
        for t, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
            print(f"{t}  ({n})")
        if not counts:
            print("no community tags yet", file=sys.stderr)
        return
    if not (args.query or args.tag or args.name or args.group):
        ap.error("give a query, --tag, --name or --group")
    results = search(load_index(args.index), args.query, args.tag, args.name, args.group, args.limit)
    for r in results:
        if args.json:
            print(json.dumps({**r, "url": url_of(r)}, ensure_ascii=False))
        elif args.md:
            print(f"![{r['d']}]({url_of(r)})  <!-- {display_name(r['n'])} -->")
        else:
            print(f"{r['k']} | {display_name(r['n'])} | {','.join(r['t'] + r.get('x', []))} | {r['d']} | {url_of(r)}")
    if not results:
        print("no matches", file=sys.stderr)


if __name__ == "__main__":
    main()

"""Pick a small, varied set of combos for a project and print ready-to-paste snippets.

usage: python scripts/brandkit.py "cozy terminal tool" [--level restrained|balanced|maximal] [--format md|html|json]

The picks never share a source emoji, so a set reads as a family instead of repeats. How many
picks you get depends on the level: restrained = a logo only, balanced = logo plus section
markers, maximal = logo, section markers and extras for lists and callouts.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import display_name  # noqa: E402
from search import DEFAULT_INDEX, load_index, search, url_of  # noqa: E402

LEVELS = {"restrained": 1, "balanced": 5, "maximal": 10}
SECTIONS = ["Install", "Usage", "Configuration", "Contributing", "License"]
ROLES = ["logo"] + SECTIONS + ["list bullet", "note", "warning", "tip"]


LETTERING = re.compile(r"\b(?:(?i:text|sign|letters?|word|label|badge|button))\b|\b[A-Z]{3,}\b")  # words, or SHOUTED words like COOL


def pick(rows, query, count, tag=None):
    """Best matches first, skipping combos that are mostly lettering (they read badly small) and
    any combo that reuses a source emoji already picked."""
    chosen, used = [], set()
    # First only combos whose description or names match the query; mood-tag-only matches fill any gap.
    for require_content in (True, False):
        for r in search(rows, query, tag=tag, limit=max(count * 60, 300), require_content=require_content):
            if LETTERING.search(r["d"]) or r["a"] in used or r["b"] in used:
                continue
            chosen.append(r)
            used.update((r["a"], r["b"]))
            if len(chosen) == count:
                return chosen
    return chosen


def plan(picks):
    return [{"role": ROLES[i] if i < len(ROLES) else f"extra {i}", "key": r["k"], "emoji": display_name(r["n"]),
             "description": r["d"], "tags": r["t"], "url": url_of(r)} for i, r in enumerate(picks)]


def as_markdown(items, name):
    if not items:
        return ""
    logo = items[0]
    out = [f'<p align="center"><img src="{logo["url"]}" width="128" alt="{logo["description"]}"></p>',
           f'<h1 align="center">{name}</h1>', ""]
    for it in items[1:]:
        if it["role"] in SECTIONS:
            out.append(f'## <img src="{it["url"]}" height="28" alt="{it["description"]}"> {it["role"]}')
    extras = [it for it in items if it["role"] not in SECTIONS and it is not logo]
    if extras:
        out += ["", "Extras: " + ", ".join(f'{it["role"]}: <img src="{it["url"]}" height="20" alt="{it["description"]}">' for it in extras)]
    return "\n".join(out)


def as_html(items):
    if not items:
        return ""
    logo = items[0]
    return (f'<link rel="icon" href="{logo["url"]}" type="image/png">\n'
            f'<!-- logo: {logo["description"]} ({logo["emoji"]}). Hosted by Google; copy the file locally if the site must not depend on it. -->')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("--level", choices=LEVELS, default="balanced")
    ap.add_argument("--format", choices=("md", "html", "json"), default="md")
    ap.add_argument("--name", default="Project Name")
    ap.add_argument("--tag")
    ap.add_argument("--index", default=DEFAULT_INDEX)
    args = ap.parse_args()
    items = plan(pick(load_index(args.index), args.query, LEVELS[args.level], args.tag))
    if not items:
        sys.exit("no matches; try broader words")
    if args.format == "json":
        print(json.dumps(items, ensure_ascii=False, indent=1))
    elif args.format == "html":
        print(as_html(items))
    else:
        print(as_markdown(items, args.name))


if __name__ == "__main__":
    main()

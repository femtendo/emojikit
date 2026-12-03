"""Merge the catalog with the captions into the compressed index the search tool reads.

usage: python scripts/build_index.py [--catalog work/catalog.jsonl] [--captions work/captions.jsonl]
                                     [--out data/index.jsonl.gz]
Rows without a caption are left out and counted, so the index never holds an empty description.
"""
import argparse
import gzip
import json
import os


def merge(catalog, captions):
    """catalog: iterable of rows; captions: {key: {"d":..., "t":[...]}}. Returns (rows, missing_count)."""
    rows, missing = [], 0
    for e in catalog:
        c = captions.get(e["k"])
        if not c:
            missing += 1
            continue
        row = {k: e[k] for k in ("k", "a", "b", "dt", "n") + tuple(x for x in ("u", "c") if x in e)}
        row["d"], row["t"] = c["d"], c["t"]
        rows.append(row)
    return rows, missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog", default="work/catalog.jsonl")
    ap.add_argument("--captions", default="work/captions.jsonl")
    ap.add_argument("--gone", default="work/gone.jsonl", help="combos whose image does not exist")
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
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with gzip.open(args.out, "wt", encoding="utf-8", compresslevel=9) as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"{len(rows)} combos indexed, {len(gone)} left out (image not hosted), {missing} without a caption "
          f"(rerun caption.py), size {os.path.getsize(args.out) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()

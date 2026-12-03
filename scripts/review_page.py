"""A review page for human verification: every described combo with its picture, source emoji names and
description, and right/wrong buttons. Verdicts are saved to a file and can be exported.

usage:
  python scripts/review_page.py --serve [--port 8700]     # live: refresh the page to see newly written captions
  python scripts/review_page.py --out work/review         # static copy: index.html + data.js, open the file directly

The server listens on the loopback address only. Verdicts go to work/verdicts.jsonl (append-only, last one wins).
"""
import argparse
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import risk  # noqa: E402

TEMPLATE = os.path.join(HERE, "review.html")


def build_rows(catalog, captions, recheck=None, refined=None):
    """Compact rows [k, a, b, dt, n, description, tags, explicit url or "", groups, risk flags, risk score, second-pass description, refined-prompt description] for combos
    that have a caption. Flags come from risk.py; "cat:" flags mean the tags or category look off."""
    recheck, refined = recheck or {}, refined or {}
    dup = risk.duplicate_counts(c["d"] for c in captions.values())
    sigs = risk.signatures((e["n"], captions[e["k"]]["d"]) for e in catalog if e["k"] in captions)
    rows = []
    for e in catalog:
        c = captions.get(e["k"])
        if not c:
            continue
        groups = e.get("c", [])
        fl = risk.flags(e["n"], c["d"], c["t"], groups, dup[c["d"].lower().strip(" .")], sigs,
                         recheck[e["k"]]["d"] if e["k"] in recheck else None)
        rows.append([e["k"], e["a"], e["b"], e["dt"], e["n"], c["d"], c["t"], e.get("u", ""), groups, fl, risk.score(fl),
                     recheck[e["k"]]["d"] if e["k"] in recheck else "",
                     refined[e["k"]]["d"] if e["k"] in refined else ""])
    return rows


def read_jsonl(path):
    out = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except ValueError:  # a line still being written
                        pass
    return out


def latest_verdicts(path):
    """{key: {"s": "ok"|"bad", "d": correction}}; an empty verdict removes an earlier one."""
    state = {}
    for rec in read_jsonl(path):
        if rec.get("s") in ("ok", "bad"):
            state[rec["k"]] = {"s": rec["s"], "d": rec.get("d", "")}
        else:
            state.pop(rec.get("k"), None)
    return state


def load_rows(catalog_path, captions_path, recheck_path="work/recheck.jsonl", refined_path="work/refined.jsonl"):
    captions = {r["k"]: r for r in read_jsonl(captions_path)}
    recheck = {r["k"]: r for r in read_jsonl(recheck_path)}
    refined = {r["k"]: r for r in read_jsonl(refined_path)}
    return build_rows(read_jsonl(catalog_path), captions, recheck, refined)


def serve(args):
    cache = {"mtime": None, "body": b"[]"}

    def data_body():
        mtime = os.path.getmtime(args.captions) if os.path.exists(args.captions) else None
        if mtime != cache["mtime"] or time.time() - cache.get("at", 0) > 30:
            cache.update(mtime=mtime, at=time.time(),
                         body=json.dumps(load_rows(args.catalog, args.captions), ensure_ascii=False, separators=(",", ":")).encode())
        return cache["body"]

    class Handler(BaseHTTPRequestHandler):
        def send(self, code, body=b"", ctype="application/json"):
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                with open(TEMPLATE, "rb") as f:
                    self.send(200, f.read(), "text/html")
            elif self.path == "/favicon.ico":
                self.send(204)
            elif self.path.startswith("/data.json"):
                self.send(200, data_body())
            elif self.path.startswith("/verdicts"):
                self.send(200, json.dumps(latest_verdicts(args.verdicts)).encode())
            else:
                self.send(404)

        def do_POST(self):
            if self.path != "/verdict":
                return self.send(404)
            try:
                rec = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                line = {"k": str(rec["k"]), "s": rec.get("s", ""), "d": str(rec.get("d", "")), "ts": int(time.time())}
            except (ValueError, KeyError):
                return self.send(400)
            os.makedirs(os.path.dirname(args.verdicts) or ".", exist_ok=True)
            with open(args.verdicts, "a", encoding="utf-8") as f:
                f.write(json.dumps(line, ensure_ascii=False) + "\n")
            self.send(204)

        def log_message(self, *a):
            pass

    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"review page: http://localhost:{args.port}/  (Ctrl+C to stop)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


def write_static(args):
    rows = load_rows(args.catalog, args.captions)
    os.makedirs(args.out, exist_ok=True)
    with open(TEMPLATE, encoding="utf-8") as f:
        html = f.read()
    with open(os.path.join(args.out, "index.html"), "w", encoding="utf-8") as f:
        f.write(html.replace('<script>\nconst URL_BASE', '<script src="data.js"></script>\n<script>\nconst URL_BASE', 1))
    with open(os.path.join(args.out, "data.js"), "w", encoding="utf-8") as f:
        f.write("window.DATA=" + json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print(f"{len(rows)} combos written to {args.out}/index.html")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog", default="work/catalog.jsonl")
    ap.add_argument("--captions", default="work/captions.jsonl")
    ap.add_argument("--verdicts", default="work/verdicts.jsonl")
    ap.add_argument("--serve", action="store_true")
    ap.add_argument("--port", type=int, default=8700)
    ap.add_argument("--out", default="work/review")
    args = ap.parse_args()
    serve(args) if args.serve else write_static(args)


if __name__ == "__main__":
    main()

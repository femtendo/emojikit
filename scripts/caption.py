"""Describe every catalog combo with any OpenAI-compatible vision model.

Combos are grouped nine to a numbered contact sheet. The model answers per tile number, and each
answer is checked before it is saved. Output is append-only, so an interrupted run resumes where
it stopped, and combos that failed validation are retried on the next run.

Configuration (environment variables):
  EMOJIKIT_BASE_URL    required, e.g. https://host/v1
  EMOJIKIT_MODEL       required
  EMOJIKIT_API_KEY     optional bearer token
  EMOJIKIT_PRICE_IN    USD per 1M input tokens  (default 0)
  EMOJIKIT_PRICE_OUT   USD per 1M output tokens (default 0)
  EMOJIKIT_MAX_USD     stop before spending more than this (default 5)
  EMOJIKIT_EXTRA_BODY  JSON merged into each request, e.g. to turn model reasoning off

usage: python scripts/caption.py [--catalog work/catalog.jsonl] [--out work/captions.jsonl]
                                 [--workers 8] [--limit N]
"""
import argparse
import base64
import io
import json
import os
import sys
import threading
import time
import urllib.request
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import PROMPT, PROMPT_REFINED, build_hints, http_get, image_url, make_sheet, parse_response  # noqa: E402

PER_SHEET = 9
RETRIES = 2


class Config:
    def __init__(self, env=os.environ):
        self.base = env["EMOJIKIT_BASE_URL"].rstrip("/")
        self.model = env["EMOJIKIT_MODEL"]
        self.key = env.get("EMOJIKIT_API_KEY", "")
        self.price_in = float(env.get("EMOJIKIT_PRICE_IN", 0)) / 1e6
        self.price_out = float(env.get("EMOJIKIT_PRICE_OUT", 0)) / 1e6
        self.max_usd = float(env.get("EMOJIKIT_MAX_USD", 5))
        self.extra = json.loads(env.get("EMOJIKIT_EXTRA_BODY", "{}"))
        self.refined = False


def call_model(cfg, sheet_png, prompt):
    body = {
        "model": cfg.model, "temperature": 0, "max_tokens": 900,
        "messages": [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(sheet_png).decode()}},
            {"type": "text", "text": prompt}]}],
    }
    body.update(cfg.extra)
    headers = {"Content-Type": "application/json"}
    if cfg.key:
        headers["Authorization"] = "Bearer " + cfg.key
    req = urllib.request.Request(cfg.base + "/chat/completions", data=json.dumps(body).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.load(resp)
    usage = data.get("usage", {})
    cost = usage.get("prompt_tokens", 0) * cfg.price_in + usage.get("completion_tokens", 0) * cfg.price_out
    return data["choices"][0]["message"].get("content") or "", cost


def entry_url(e):
    return e.get("u") or image_url(e["a"], e["b"], e["dt"])


def caption_group(cfg, group, gone=None):
    """Returns (records, cost). records are {"k","d","t"}; empty when the group could not be validated.

    Combos whose image does not exist (HTTP 404) are left out of the sheet and their keys appended to
    `gone`; any other fetch problem skips the whole sheet so a rerun retries it.
    """
    import urllib.error

    from PIL import Image

    images, kept = [], []
    try:
        for e in group:
            try:
                images.append(Image.open(io.BytesIO(http_get(entry_url(e)))))
                kept.append(e)
            except urllib.error.HTTPError as exc:
                if exc.code != 404:
                    raise
                if gone is not None:
                    gone.append(e["k"])
        if not kept:
            return [], 0.0
        group = kept
        sheet = make_sheet(images)
    except Exception as exc:  # image host unreachable or a file that will not decode: skip, a rerun retries
        print(f"  image fetch failed ({type(exc).__name__}), skipping sheet", file=sys.stderr)
        return [], 0.0
    prompt = (PROMPT_REFINED if getattr(cfg, "refined", False) else PROMPT).format(hints=build_hints(group))
    total = 0.0
    for attempt in range(RETRIES + 1):
        try:
            text, cost = call_model(cfg, sheet, prompt)
        except Exception as exc:  # network error, rate limit, server error: back off and retry
            print(f"  request failed ({type(exc).__name__}), retrying", file=sys.stderr)
            time.sleep(2 * (attempt + 1))
            continue
        total += cost
        parsed = parse_response(text, len(group))
        if parsed:
            return [{"k": e["k"], "d": parsed[i][0], "t": parsed[i][1]} for i, e in enumerate(group, 1)], total
    return [], total


def read_done(path, gone_path=None):
    """Keys already captioned (plus keys known to have no image) and the money spent so far."""
    done, spent = set(), 0.0
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    rec = json.loads(line)
                    done.add(rec["k"])
                    spent += rec.get("cost", 0.0)
    if gone_path and os.path.exists(gone_path):
        with open(gone_path, encoding="utf-8") as f:
            done.update(json.loads(line)["k"] for line in f if line.strip())
    return done, spent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog", default="work/catalog.jsonl")
    ap.add_argument("--out", default="work/captions.jsonl")
    ap.add_argument("--gone", default="work/gone.jsonl", help="combos whose image does not exist (HTTP 404)")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--refined", action="store_true", help="use the prompt that asks for exact face expressions")
    ap.add_argument("--limit", type=int, default=0, help="only caption this many combos (testing)")
    args = ap.parse_args()
    cfg = Config()
    cfg.refined = args.refined

    with open(args.catalog, encoding="utf-8") as f:
        catalog = [json.loads(line) for line in f if line.strip()]
    done, spent = read_done(args.out, args.gone)
    todo = [e for e in catalog if e["k"] not in done]
    if args.limit:
        todo = todo[: args.limit]
    groups = [todo[i:i + PER_SHEET] for i in range(0, len(todo), PER_SHEET)]
    print(f"{len(done)} done, {len(todo)} to do in {len(groups)} sheets; spent so far ${spent:.4f} (limit ${cfg.max_usd})")

    lock = threading.Lock()
    state = {"spent": spent, "ok": 0, "failed": 0, "stop": False}

    def work(group):
        if state["stop"]:
            return
        gone = []
        records, cost = caption_group(cfg, group, gone)
        with lock:
            if gone:
                with open(args.gone, "a", encoding="utf-8") as f:
                    f.writelines(json.dumps({"k": k}) + "\n" for k in gone)
            state["spent"] += cost
            if records:
                # Spread the sheet's cost over its combos so a later resume can total it from the file.
                with open(args.out, "a", encoding="utf-8") as f:
                    for r in records:
                        r["cost"] = cost / len(records)
                        f.write(json.dumps(r, ensure_ascii=False) + "\n")
                state["ok"] += len(records)
            else:
                state["failed"] += len(group) - len(gone)
            if state["spent"] >= cfg.max_usd:
                state["stop"] = True
            n = state["ok"] + state["failed"]
            if (n // PER_SHEET) % 100 == 0:
                print(f"  {state['ok']} captioned, {state['failed']} failed, ${state['spent']:.4f}", flush=True)

    with ThreadPoolExecutor(args.workers) as ex:
        pending = set()
        for g in groups:
            if state["stop"]:
                break
            pending.add(ex.submit(work, g))
            if len(pending) >= args.workers * 2:
                finished, pending = wait(pending, return_when=FIRST_COMPLETED)
                for fut in finished:
                    fut.result()
        for fut in pending:
            fut.result()
    print(f"finished: {state['ok']} captioned, {state['failed']} failed (rerun to retry), spent ${state['spent']:.4f}")
    if state["stop"]:
        print(f"stopped at the ${cfg.max_usd} limit; rerun with a higher EMOJIKIT_MAX_USD to continue")


if __name__ == "__main__":
    main()

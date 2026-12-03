"""Release hygiene: nothing machine-specific, private or attribution-related may ship in the repo."""
import gzip
import json
import os
import re

ROOT = os.path.join(os.path.dirname(__file__), "..")
SKIP_DIRS = {".git", "work", "review", "__pycache__", ".pytest_cache"}
THIS_FILE = os.path.abspath(__file__)

# Built from pieces so this file does not contain the strings it searches for.
BANNED = [
    "." + "claude",
    "Generated " + "with",
    "Co-Authored" + "-By",
    "Claude " + "Code",
    "C:" + "\\Users",
    "C:" + "/Users",
    "/Users" + "/",
    "/home" + "/",
    "AppData",
]
IP = re.compile(r"\b(?!127\.0\.0\.1\b)\d{1,3}(?:\.\d{1,3}){3}\b")  # the loopback address is not machine-specific
SECRET = re.compile(r"sk-[A-Za-z0-9_-]{20,}|eyJ[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def repo_files():
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            yield os.path.join(base, f)


def text_files():
    for p in repo_files():
        if p.endswith((".gz", ".png", ".jpg", ".pyc")) or os.path.abspath(p) == THIS_FILE:
            continue
        yield p


def test_no_banned_strings_in_text_files():
    problems = []
    for p in text_files():
        text = open(p, encoding="utf-8", errors="replace").read()
        for b in BANNED:
            if b.lower() in text.lower():
                problems.append(f"{os.path.relpath(p, ROOT)}: {b!r}")
        if IP.search(text):
            problems.append(f"{os.path.relpath(p, ROOT)}: IP address")
        if SECRET.search(text):
            problems.append(f"{os.path.relpath(p, ROOT)}: secret-looking token")
        if EMAIL.search(text):
            problems.append(f"{os.path.relpath(p, ROOT)}: email address")
    assert not problems, problems


def test_no_claude_folder_or_image_files():
    for p in repo_files():
        rel = os.path.relpath(p, ROOT)
        assert not rel.lower().startswith("." + "claude"), rel
        assert not rel.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp")), f"image shipped: {rel}"


def test_index_has_no_machine_specific_text_if_present():
    path = os.path.join(ROOT, "data", "index.jsonl.gz")
    if not os.path.exists(path):
        return
    bad = ("C:" + "\\", "/Users" + "/", "Generated " + "with")
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            assert row["d"].strip() and all(x not in line for x in bad), row["k"]

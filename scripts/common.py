"""Shared helpers: catalog URLs, the captioning prompt, contact sheets, response validation."""
import io
import json
import re
import urllib.request

USER_AGENT = "emojikit/0.1"
URL_BASE = "https://www.gstatic.com/android/keyboard/emojikitchen"

TAGS = ("cute", "spooky", "cozy", "techy", "fancy", "funny", "sad", "angry",
        "love", "food", "nature", "sporty", "magic", "retro", "chill")

# An alternative that asks for the exact face expression and for both emoji to be named was tried on about
# 9,450 combos and rejected: in a 30-combo check 12 needed fixes, and most put the original text back. It
# repeated emoji names and added details that are not drawn.
PROMPT = (
    "Each numbered tile is ONE image made by merging two emoji. The two emoji per tile: {hints}. "
    "Describe what is actually drawn and how the two combine. "
    'JSON only: [{{"n":1,"d":"<=12 words, concrete","t":[3 of: ' + ",".join(TAGS) + "]}}]"
)

# Post-processing, no model involved. For these expression emoji a generic "sad face" or "scared face" in the
# description is replaced by the emoji's own name ("a sad face on the blade" -> "a confused face on the blade").
# A 30-combo check by hand found all 30 right.
EXPRESSIONS = ("anguished", "fearful", "confused", "unamused")
GENERIC_EXPRESSION = re.compile(r"\b(sad|scared|worried|upset|unhappy|shocked)\b(?= (?:facial )?(?:faces?|expressions?)\b)", re.I)


def name_expression(names, desc):
    """Names like 'shovel-confused'. Returns desc unchanged unless exactly one source is an expression
    emoji whose name the description lacks and a generic expression word can be swapped for it."""
    found = [p for p in names.split("-") if p in EXPRESSIONS]
    if len(found) != 1 or found[0] in desc.lower():
        return desc
    m = GENERIC_EXPRESSION.search(desc)
    if not m:
        return desc
    word = found[0].capitalize() if m.group(0)[0].isupper() else found[0]
    new = desc[:m.start()] + word + desc[m.end():]
    return re.sub(r"\b([Aa]) (?=[aeiou])", lambda x: x.group(1) + "n ", new)


# Emoji whose merged picture is not what the name suggests. Added to the hint of any tile that uses them.
NOTES = {
    "mirror_ball": "a disco dancer in a suit whose head is the other emoji (the mirror ball itself is not drawn)",
}

TILE = 256

# Priority groups, derived from Google's own emoji categories (no model involved). Flags are not a group:
# Emoji Kitchen supports no flag emoji.
GROUPS = ("animal", "tech", "heart", "food", "symbol")
TECH_SUBCATEGORIES = {"computer", "phone", "light & video", "science", "sound"}


def emoji_groups(entry):
    """Priority groups for one emoji's metadata entry (a dict with category, subcategory, alt)."""
    cat, sub, alt = entry.get("category", ""), entry.get("subcategory", ""), entry.get("alt", "")
    found = set()
    if cat == "animals & nature" and sub.startswith("animal") or sub == "monkey-face":
        found.add("animal")
    if cat == "objects" and sub in TECH_SUBCATEGORIES:
        found.add("tech")
    if sub == "heart" or "heart" in alt.lower():
        found.add("heart")
    if cat == "food & drink":
        found.add("food")
    if cat == "symbols":
        found.add("symbol")
    return found


def codepoint_path(cp):
    """'2764-fe0f' -> 'u2764-ufe0f' (the form used in image URLs)."""
    return "u" + "-u".join(cp.split("-"))


def image_url(a, b, date):
    """Hosted image URL for a pair; a and b are in URL order, as stored in the catalog."""
    return f"{URL_BASE}/{date}/{codepoint_path(a)}/{codepoint_path(a)}_{codepoint_path(b)}.png"


def display_name(alt):
    """'wastebasket-drooling_face' -> 'wastebasket + drooling face'."""
    return alt.replace("_", " ").replace("-", " + ")


def http_get(url, timeout=30, tries=4):
    """GET with a few retries and growing pauses for dropped connections and server errors."""
    import time

    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except OSError as exc:  # URLError, HTTPError, timeouts and connection resets all derive from OSError
            if getattr(exc, "code", None) == 404 or attempt == tries - 1:  # 404: the file does not exist, retrying cannot help
                raise
            time.sleep(1.5 * (attempt + 1))


def build_hints(entries):
    out = []
    for i, e in enumerate(entries, 1):
        hint = f"{i}={display_name(e['n'])}"
        for part in e["n"].split("-"):
            if part in NOTES:
                hint += f" [{part.replace('_', ' ')} = {NOTES[part]}]"
        out.append(hint)
    return "; ".join(out)


def make_sheet(images):
    """Tile up to 9 PIL images into a numbered 3x3 sheet (PNG bytes). Tile numbers are drawn in the corner."""
    from PIL import Image, ImageDraw, ImageFont

    side = 1 if len(images) == 1 else 2 if len(images) <= 4 else 3
    tile = 512 if side == 1 else TILE
    sheet = Image.new("RGBA", (side * tile, side * tile), (255, 255, 255, 255))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=22)
    for i, im in enumerate(images):
        im = im.convert("RGBA").resize((tile, tile), Image.LANCZOS)
        x, y = (i % side) * tile, (i // side) * tile
        sheet.alpha_composite(im, (x, y))
        draw.rectangle([x, y, x + 30, y + 30], fill=(0, 0, 0, 255))
        draw.text((x + 7, y + 2), str(i + 1), fill=(255, 255, 255, 255), font=font)
        draw.rectangle([x, y, x + tile - 1, y + tile - 1], outline=(200, 200, 200, 255))
    buf = io.BytesIO()
    sheet.convert("RGB").save(buf, "PNG")
    return buf.getvalue()


def parse_response(text, count):
    """Validate a model reply for a sheet of `count` tiles.

    Returns {tile_number: (description, [tags])} or None when the reply is unusable.
    Every tile 1..count must be present with a non-empty description; unknown tags are dropped.
    """
    t = (text or "").strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t, flags=re.S).strip()
    try:
        items = json.loads(t)
    except (ValueError, TypeError):
        return None
    if not isinstance(items, list):
        return None
    out = {}
    for it in items:
        if not isinstance(it, dict):
            return None
        try:
            n = int(it.get("n"))
        except (TypeError, ValueError):
            return None
        d = str(it.get("d", "")).strip()
        tags = it.get("t", [])
        tags = [x.strip().lower() for x in tags if isinstance(x, str)] if isinstance(tags, list) else []
        tags = [x for x in dict.fromkeys(tags) if x in TAGS]
        if 1 <= n <= count and d and n not in out:
            out[n] = (d, tags)
    if set(out) != set(range(1, count + 1)):
        return None
    return out

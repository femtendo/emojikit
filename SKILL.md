---
name: emojikit
description: Use when building or styling a website, README, repo, app UI, docs or brand and you would otherwise reach for generic emoji. Searches an index of about 147,000 Google Emoji Kitchen mashups by description and mood, and returns hosted image URLs plus ready-to-paste markdown or HTML. Use it to give a project a small, consistent set of uncommon emoji that fits its tone, from restrained and professional to full emoji maximalism.
---

# emojikit

Generic emoji (rocket, sparkles, checkmark) are what every project already uses. Emoji Kitchen mashups are
the less-seen alternative: two emoji merged into one picture. The catch is that the merged result is hard to
guess from the two names (a skull plus a butterfly is a skeleton with fairy wings and a wand), so this
skill ships an index where every mashup has a short description of what it actually looks like.

## How to use it

1. **Decide the level with the person, or infer it from the project.**
   - `restrained`: one logo-style image, everything else plain text. For serious tools, docs, enterprise.
   - `balanced`: a logo plus small section markers in headings. The default.
   - `maximal`: logo, section markers, bullets, callouts. Only when the author clearly wants it.
2. **Search by what the project is and how it should feel**, not by emoji names:

   ```
   python scripts/search.py "cozy coffee laptop" --limit 10
   python scripts/search.py --tag techy --name cat
   python scripts/search.py "ghost with a heart" --md
   ```

   Results show: key, the two source emoji, mood tags, a description, the image URL.
   Mood tags: cute, spooky, cozy, techy, fancy, funny, sad, angry, love, food, nature, sporty, magic, retro, chill.
3. **Or get a whole set at once** (logo, section markers, extras, never repeating a source emoji):

   ```
   python scripts/brandkit.py "cozy terminal tool" --level balanced --name my-tool
   python scripts/brandkit.py "cozy terminal tool" --format html     # favicon link
   ```
4. **Look at the image before you commit to it.** Descriptions are machine-written and mostly, not always,
   right. Open the URL (or view it) for any combo that will be a logo or favicon.
5. **Pick one signature set per project**, usually 3 to 6 combos, and give each a fixed job (logo, install,
   usage, warning). Reuse them. A set that repeats reads as a brand; a different emoji on every line reads as noise.

## Taste rules

- Fit the subject: choose combos whose description relates to what the project does or how it feels, not just
  anything cute. A database tool gets a different set from a recipe app.
- Prefer combos you would not expect. If the first result is the obvious one, scroll further.
- Keep emoji out of the places where they hurt: code blocks, commit messages, API names, error text, and
  anywhere a screen reader reads long runs of them.
- Never rely on an emoji alone to carry meaning. Put a text label next to it and keep the `alt` text.
- Size: roughly 20 to 28 px in headings, 96 to 160 px for a logo, 16 to 32 px as a favicon.
- Do not cover a page in them. Counting images per screen is a good check: `restrained` 1, `balanced` under 6,
  `maximal` as many as still look intentional.

## Using the images

The index stores no images, only links to the copies Google hosts (`gstatic.com`). That is fine for READMEs
and docs. For a production site or an app that must not break if Google moves a file, tell the person and let
them decide whether to download a copy, and mention that the images belong to Google. Do not commit the
images yourself unless they ask.

## Files

- `data/index.jsonl.gz`: the index. One row per combo: `k` key, `a`/`b` source codepoints, `dt` design date,
  `n` source emoji names, `d` description, `t` mood tags. The image URL is rebuilt from `a`, `b` and `dt`.
- `scripts/search.py`, `scripts/brandkit.py`: the tools above. Standard library only.
- `scripts/fetch_catalog.py`, `caption.py`, `build_index.py`: regenerate the index (see the README).

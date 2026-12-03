---
name: emojikit
description: Use when building or styling a website, README, repo, app UI, docs or brand and you would otherwise reach for generic emoji. Searches an index of about 147,000 Google Emoji Kitchen mashups by description and mood, and returns hosted image URLs plus ready-to-paste markdown or HTML. Use it to give a project a small, consistent set of uncommon emoji that fits its tone, from restrained and professional to full emoji maximalism.
---

# emojikit

Generic emoji (rocket, sparkles, checkmark) are what every project already uses. Emoji Kitchen mashups are
the less-seen alternative: two emoji merged into one picture. The catch is that the merged result is hard to
guess from the two names (a skull plus a butterfly is a skeleton with fairy wings and a wand), so this
skill ships an index where every mashup has a short description of what it actually looks like.

## Running the tools

The scripts live in this skill's own folder, not in the project you are working on. Run them with the full
path to that folder (shown when the skill loads), for example
`python "<skill folder>/scripts/search.py" "cozy coffee"`. They need only Python 3.10+. In the examples below,
`search.py` and `brandkit.py` mean that full path.

## How to use it

1. **Decide the level with the person, or infer it from the project.**
   - `restrained`: one logo-style image, everything else plain text. For serious tools, docs, enterprise.
   - `balanced`: a logo plus small section markers in headings. The default.
   - `maximal`: logo, section markers, bullets, callouts. Only when the author clearly wants it.
2. **Search by what the project is and how it should feel**, not by emoji names:

   ```
   search.py "cozy coffee laptop" --limit 10
   search.py "sleepy" --group animal           # groups: animal, tech, heart, food, symbol
   search.py --tag techy --name robot
   search.py --tags                            # community groups people have added, e.g. coffee-shop
   search.py --tag coffee-shop                 # everything in one group
   search.py "ghost with a heart" --md          # ready-to-paste markdown
   ```

   Each result shows the key, the two source emoji, mood tags, a description and the image URL.
   Mood tags: cute, spooky, cozy, techy, fancy, funny, sad, angry, love, food, nature, sporty, magic, retro, chill.
   There are no flag emoji in Emoji Kitchen, so do not search for flags.
3. **`brandkit.py` gives a starting set**, never a final one:

   ```
   brandkit.py "cozy terminal tool" --level balanced --name my-tool
   brandkit.py "cozy terminal tool" --format html      # favicon link
   ```

   The first one or two picks are usually strong. Further picks get weaker, because fewer combos match the
   query closely. Replace weak ones with a targeted search for that job (see the examples).
4. **Look at the image before you commit to it.** Descriptions are machine-written and mostly, not always,
   right. Open the URL (or view it) for any combo that will be a logo or favicon.
5. **Pick one signature set per project**, usually 3 to 6 combos, and give each a fixed job (logo, install,
   usage, warning). Reuse them. A set that repeats reads as a brand; a different emoji on every line reads as noise.

## Examples

**Restrained**: a logo and nothing else. `brandkit.py "cozy terminal tool" --level restrained` returns
"fondue + hammer and wrench: Fondue pot with tools dipping into cheese." Use it once at the top of the README,
about 128 px, with the project name as text beside it.

**Balanced**: this repository's own README. Logo from `search.py "chef cooking pot mixing"` (a chef whose head
is a fondue pot, a kitchen pun for the project). Section markers, each from its own targeted search:
"Use" from `"magnifying glass search"` (a magnifying glass over a ladybug), "Regenerate" from
`"robot gear machine"` (a robot with gears on its head), "Review" from `"check mark sparkle approved"`
(a crab on a checklist). Four markers, one logo, 28 px in headings, a text label on every one.

**Maximal**: the balanced set, plus fixed roles for the small stuff, each from a targeted search. Warning
callouts from `"warning danger caution"` (for example a warning triangle over a scorpion), tips from
`"idea lightbulb tip"` (a lightbulb above a koala). Keep each role's emoji the same everywhere so it still
reads as one system. If it starts to look like noise, drop back to balanced.

## Taste rules

- Fit the subject: choose combos whose description relates to what the project does or how it feels, not just
  anything cute. A database tool gets a different set from a recipe app.
- Prefer combos you would not expect. If the first result is the obvious one, scroll further.
- Avoid combos whose picture is mostly lettering (a sign saying COOL or FREE); they are unreadable small.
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
  `n` source emoji names, `d` description, `t` mood tags, `c` priority groups, `x` community tags. The image URL is rebuilt from
  `a`, `b` and `dt`.
- `scripts/search.py`, `scripts/brandkit.py`: the tools above. Standard library only.
- `scripts/fetch_catalog.py`, `caption.py`, `build_index.py`: regenerate the index (see the README).
- `scripts/review_page.py`, `data/reviews.jsonl`: a page for checking descriptions, and the list of human
  checks and fixes applied to the index. Rows with `"v": 1` have been checked by a person.

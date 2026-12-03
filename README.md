# emojikit

A searchable index of every Google Emoji Kitchen mashup, with a plain-language description of what each one
actually looks like, plus tools to pick a small matching set for a project and paste it into a README, docs
or site.

Emoji Kitchen merges two emoji into one picture. The result is often not what the two names suggest, so
choosing by name alone goes wrong. Each entry here carries a short description and mood tags, so you can
search for the feeling you want ("cozy", "spooky", "techy") instead of guessing pairs.

- **About 147,000 combos**, the newest design of every pair.
- **No images stored.** Each result is a link to the copy Google hosts. Those images belong to Google.
- **Works as a skill** (`SKILL.md`) for coding agents, and as plain command-line tools.
- **Standard library only** for searching. Pillow is needed only to regenerate the index.

## Use

```
python scripts/search.py "cozy coffee laptop"            # search descriptions, tags and names
python scripts/search.py --tag techy --name robot --md   # filter, print markdown images
python scripts/brandkit.py "cozy terminal tool" --name my-tool          # logo + section markers
python scripts/brandkit.py "cozy terminal tool" --level restrained      # a single logo
python scripts/brandkit.py "cozy terminal tool" --format html           # favicon link
```

`--level` is `restrained` (one logo), `balanced` (logo + section markers, default) or `maximal` (logo,
sections, bullets, callouts). Picks never share a source emoji, so a set reads as a family.

Mood tags: cute, spooky, cozy, techy, fancy, funny, sad, angry, love, food, nature, sporty, magic, retro, chill.

### As an agent skill

Copy this folder into your agent's skills directory. `SKILL.md` explains when to use it, how to choose a
level, and taste rules (one signature set per project, text labels next to emoji, none in code or commit
messages).

## Data format

`data/index.jsonl.gz`, one JSON object per line:

| field | meaning |
|---|---|
| `k` | stable key: the two codepoints, sorted |
| `a`, `b` | source emoji codepoints, in the order the image URL uses |
| `dt` | design date, part of the image URL |
| `n` | source emoji names, e.g. `watch-ginger_root` |
| `d` | short description of what is drawn |
| `t` | mood tags from the list above |
| `u` | explicit URL, only when it differs from the standard pattern |

URL: `https://www.gstatic.com/android/keyboard/emojikitchen/{dt}/u{a}/u{a}_u{b}.png`
(codepoint sequences such as `2764-fe0f` become `u2764-ufe0f`).

Descriptions are written by a vision model from the images and checked for shape, not for truth. In a
hand-labeled sample about 95% of the key objects were named correctly. Look at an image before using it as
a logo.

## Regenerate the index

Needs Python 3.10+ and Pillow.

```
python scripts/fetch_catalog.py                 # download the combination list -> work/catalog.jsonl
python scripts/caption.py --workers 12          # describe every combo -> work/captions.jsonl
python scripts/build_index.py                   # merge -> data/index.jsonl.gz
```

`caption.py` works with any OpenAI-compatible vision endpoint, configured by environment variables:

```
EMOJIKIT_BASE_URL=https://your-provider/v1
EMOJIKIT_MODEL=your-vision-model
EMOJIKIT_API_KEY=...                 # if the endpoint needs one
EMOJIKIT_PRICE_IN=0.03               # USD per 1M input tokens, used for the spend limit
EMOJIKIT_PRICE_OUT=0.12              # USD per 1M output tokens
EMOJIKIT_MAX_USD=5                   # stops before spending more than this
EMOJIKIT_EXTRA_BODY='{"reasoning":{"enabled":false}}'   # provider-specific request fields
```

Nine combos go on one numbered contact sheet and the model answers by tile number; every answer is validated
and anything malformed is retried, then skipped and picked up on the next run. Output is append-only, so an
interrupted run resumes. A full run is roughly 16,000 requests and costs about a dollar on a small
vision model with reasoning turned off.

## Review the descriptions by hand

```
python scripts/review_page.py --serve        # then open http://localhost:8700/
python scripts/review_page.py --out work/review   # or write a static copy and open index.html
```

A grid of every described combo: the picture, the two source emoji names, the description and the tags, with
**right / wrong** buttons and an optional "what it really shows" field. The default order is a seeded random
shuffle, so the first pages are a fair sample; the header shows how many you have reviewed and the share
marked wrong. You can also search, filter by tag or review status, and export the verdicts as JSON.
In `--serve` mode the page reads the captions file on every refresh (so it shows combos as they are
written) and saves verdicts to `work/verdicts.jsonl`. The server listens on the loopback address only.

Combos whose image Google does not host (HTTP 404) are skipped and listed in `work/gone.jsonl`.

## Tests

```
python -m pytest
```

## License

Code: MIT, see `LICENSE`. The images are not part of this repository and remain Google's.

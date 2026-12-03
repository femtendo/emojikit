<p align="center"><img src="https://www.gstatic.com/android/keyboard/emojikitchen/20241021/u1f373/u1f373_u1fad5.png" width="140" alt="A chef with a fondue pot for a head, holding a frying pan"></p>

<h1 align="center">emojikit</h1>

<p align="center"><b>Emoji, but the ones nobody else is using.</b></p>

Google's Emoji Kitchen merges two emoji into one picture, and there are well over a hundred thousand of them.
Nobody can pick from that by name. A skull plus a butterfly is a skeleton with fairy wings and a wand; you
would never guess it from the two words.

emojikit is an index of all **146,976** combos where every one has a short, plain description of what it
actually looks like and a few mood tags. Search for a feeling ("cozy", "spooky", "techy") or a subject
("coffee laptop"), get an image link back, and paste it into a README, docs page or site. Use one logo and
call it restrained, or give every heading its own and call it maximal. Either way it stops looking like every
other project's rocket-and-sparkles.

It is a skill for coding agents (`SKILL.md`) and a set of small command-line tools. Searching needs nothing
but Python. **No images are stored here**: every result links to the copy Google hosts, and those images
belong to Google.

## <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20240530/u2b50/u2b50_u1f5c3-ufe0f.png" height="28" alt="A star on a card file box of folders"> Collections: groups made by people

The 15 mood tags come from a model. Collections come from people. Anyone can put combos into a group:

- **Suggest a combo for a mood.** Star it into `cozy` (or any existing tag) and send it in.
- **Start a new group.** Star combos into `coffee-shop`, `night-shift` or `release-notes` and send the group in.
- **Use them like any tag.** Once merged, `search.py --tag coffee-shop` lists the group, and `search.py "coffee"`
  also finds combos a person put there, ranked with the description matches. `search.py --tags` lists every group.

```
python scripts/review_page.py      # open review/index.html, set "star into" to a group name, star combos
                                   # press "export collections", add the lines to data/collections.jsonl
```

One line per combo and group, `{"k": "1f35b_1f9ec", "tag": "lab-snacks"}`. Names are lowercase letters, digits
and single hyphens, up to 24 characters. `CONTRIBUTING.md` has the steps.

## <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20241021/u1f9ec/u1f9ec_u1f35b.png" height="28" alt="A magnifying glass over a DNA helix showing tiny curry bowls"> Why the descriptions matter

The two source names rarely tell you what you get:

| picture | source names | what is actually drawn |
|---|---|---|
| <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20241021/u1f9ec/u1f9ec_u1f35b.png" height="72" alt="Magnifying glass over a DNA helix showing curry bowls"> | dna + curry | a magnifying glass over a DNA helix, the lens full of tiny curry bowls |
| <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20241021/u1f373/u1f373_u1fad5.png" height="72" alt="Chef with a fondue pot head"> | fried egg + fondue | a chef whose head is a fondue pot on a flame, holding a pan |
| <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20240530/u1f4da/u1f4da_u1f4fa.png" height="72" alt="A television held open like a book"> | books + tv | a retro television sitting in an open book, held by two hands |

## <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20240206/u1f4bb/u1f4bb_u1f4e6.png" height="28" alt="A laptop showing a cardboard package"> Demo: one project, three levels

A made-up project, `pomodoro`, a small command-line task timer. Each pick came from a search by what is drawn
and was looked at before it was kept. The same five combos serve every level, so it reads as one set.

| job | picture | search that found it | what is drawn |
|---|---|---|---|
| logo | <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20241021/u2705/u2705_u1f345.png" height="64" alt="Clipboard checklist with tomatoes and a check mark"> | `search.py "clipboard checklist check mark"` | a red clipboard, tomato checklist, green check mark |
| Install | <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20240206/u1f4bb/u1f4bb_u1f4e6.png" height="64" alt="Laptop showing a package box"> | `search.py "package box delivery"` | a laptop displaying a cardboard package |
| Configuration | <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20241021/u1f6e0-ufe0f/u1f6e0-ufe0f_u2699-ufe0f.png" height="64" alt="A gear above a torso holding a wrench"> | `search.py "gear wrench settings"` | a gear above a suited torso holding a wrench |
| tip | <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20231113/u1f4a1/u1f4a1_u1f428.png" height="64" alt="Koala under a lightbulb"> | `search.py "lightbulb idea"` | a koala looking up at a glowing lightbulb |
| warning | <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20230418/u26a0-ufe0f/u26a0-ufe0f_u1f5a8-ufe0f.png" height="64" alt="Printer with a warning triangle"> | `search.py "warning triangle caution"` | a warning triangle over a printer |

**Restrained**: the logo, nothing else.

> <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20241021/u2705/u2705_u1f345.png" width="96" alt="Clipboard checklist with tomatoes"> **pomodoro**
>
> Install, usage and configuration are plain headings.

**Balanced**: the logo plus a marker in each major heading.

> ## <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20240206/u1f4bb/u1f4bb_u1f4e6.png" height="28" alt="Laptop showing a package"> Install
> ## <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20241021/u1f6e0-ufe0f/u1f6e0-ufe0f_u2699-ufe0f.png" height="28" alt="Gear above a torso with a wrench"> Configuration

**Maximal**: the same markers, plus a fixed role for callouts.

> <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20231113/u1f4a1/u1f4a1_u1f428.png" height="24" alt="Koala under a lightbulb"> **Tip:** run `pomodoro start --long` for a 50 minute block.
>
> <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20230418/u26a0-ufe0f/u26a0-ufe0f_u1f5a8-ufe0f.png" height="24" alt="Printer with a warning triangle"> **Warning:** `pomodoro reset` clears today's log.

Not every search lands. A search for "database" finds nothing, and a few top hits needed a look to see they were
wrong. That is why the skill says to check the picture, not only the description.

## <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20250130/u1f50e/u1f50e_u1f41e.png" height="28" alt="A magnifying glass focused on a ladybug"> Use

```
python scripts/search.py "cozy coffee laptop"             # words in the description, names or tags
python scripts/search.py "sleepy" --group animal          # only combos with an animal in them
python scripts/search.py --tag techy --name robot --md    # filter, print paste-ready markdown images
python scripts/brandkit.py "cozy terminal tool" --name my-tool          # logo + section markers
python scripts/brandkit.py "cozy terminal tool" --level restrained      # a single logo
python scripts/brandkit.py "cozy terminal tool" --format html           # favicon link
```

- **Levels**: `restrained` is one logo, `balanced` (default) adds section markers, `maximal` adds markers for
  lists and callouts. Picks never share a source emoji, so a set reads as a family.
- **Mood tags**: cute, spooky, cozy, techy, fancy, funny, sad, angry, love, food, nature, sporty, magic,
  retro, chill.
- **Groups** (`--group`): animal, tech, heart, food, symbol. Ties in the ranking go to combos from these
  groups. There is no flag group, because Emoji Kitchen supports no flag emoji.

As an agent skill, copy this folder into your agent's skills directory. `SKILL.md` covers when to use it,
how to choose a level, and the taste rules (one signature set per project, a text label next to every
emoji, none in code or commit messages).

## <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20240530/u1f4da/u1f4da_u1f4fa.png" height="28" alt="A television held open like a book"> Data format

`data/index.jsonl.gz`, one JSON object per line:

| field | meaning |
|---|---|
| `k` | stable key: the two codepoints, sorted |
| `a`, `b` | source emoji codepoints, in the order the image URL uses |
| `dt` | design date, part of the image URL |
| `n` | source emoji names, e.g. `watch-ginger_root` |
| `d` | short description of what is drawn |
| `t` | mood tags from the list above |
| `c` | priority groups of the two emoji (animal, tech, heart, food, symbol), when any |
| `u` | explicit URL, only when it differs from the standard pattern |
| `v` | `1` when a person has checked the description (see `data/reviews.jsonl`) |
| `x` | community tags, from `data/collections.jsonl`, when any |

Image URL: `https://www.gstatic.com/android/keyboard/emojikitchen/{dt}/u{a}/u{a}_u{b}.png`
(codepoint sequences such as `2764-fe0f` become `u2764-ufe0f`).

## <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20250130/u2699-ufe0f/u2699-ufe0f_u1f916.png" height="28" alt="A robot face with gears on top and a claw arm"> Regenerate the index

Needs Python 3.10+ and Pillow.

```
python scripts/fetch_catalog.py                 # download the combination list -> work/catalog.jsonl
python scripts/caption.py --workers 12          # describe every combo -> work/captions.jsonl
python scripts/build_index.py                   # merge, then apply data/reviews.jsonl and data/collections.jsonl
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

Emoji whose merged picture differs from their name (for example the mirror ball, which becomes a disco dancer
wearing the other emoji as a head) get a note in `NOTES` in `scripts/common.py`, added to the prompt. Nine
combos go on one numbered contact sheet and the model answers by tile number; every answer is validated
and anything malformed is retried, then skipped and picked up on the next run. Output is append-only, so an
interrupted run resumes. Combos whose image does not exist (HTTP 404) are skipped and recorded in
`work/gone.jsonl`. The shipped index took about 16,300 requests and under a dollar on a small vision model
with reasoning turned off.

## <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20241021/u2705/u2705_u1f980.png" height="28" alt="A crab on an orange clipboard with a green check mark"> Check and fix descriptions

```
python scripts/review_page.py          # builds review/index.html from data/index.jsonl.gz
```

Open `review/index.html` in a browser. It needs only the shipped index, no server and no model access.

- **Grid**: every combo with its picture, source names, description and tags, ✓ right / ✗ wrong buttons and a
  "what it really shows" field. The default order is a seeded random shuffle, so the first pages are a fair sample.
- **High risk**: descriptions most likely to be wrong first (the same text copied onto several combos, or text that
  seems to leave out one of the two source emoji). Marking one right, or wrong with a fix, takes it off the list.
  **review high risk one by one** shows one at a time with big buttons (keys Y, N, S, B).
- **Category mismatch**: combos whose first mood tag nothing in the description supports.
- **Collections**: star combos into a named group and export the groups (see above).

Marks stay in your browser. **export reviews** downloads them as lines for `data/reviews.jsonl`, which is how a
fix gets into the index: see `CONTRIBUTING.md`. `python scripts/build_index.py` applies that file on top of the
model text, and it survives regenerating the index.

## <img src="https://www.gstatic.com/android/keyboard/emojikitchen/20241021/u1f9ec/u1f9ec_u1f35b.png" height="28" alt="A magnifying glass over a DNA helix showing curry bowls"> How accurate it is

Descriptions are written by a vision model from the images and checked for shape, not for truth. One
measurement exists: a hand-labeled sample of 54 combos, scored by keyword, where about 95% of the key objects
were named. That is not an audit of the whole index. A further 193 combos have been checked by hand
(`data/reviews.jsonl`): 134 were right as written and 59 have a hand-written or hand-approved description. Those were picked from the likeliest-wrong list, so
they overstate the error rate. The usual miss was a face emoji described as just "a sad face" or "a smiling
ball", so an alternative prompt that asks for exact expressions was tried on about 9,450 combos. A 30-combo check by
hand preferred the original text in most cases (it repeated emoji names and added details that are not drawn),
so the original descriptions stay. One narrow, rule-based fix is applied by `build_index.py`: for combos with an
anguished, fearful, confused or unamused emoji, a generic "sad face" or "scared face" becomes that expression
(about 550 descriptions; all 30 checked by hand were right). Look at an image before using it as a logo, and use the review page's random order to measure a real
error rate.

24 combos are left out because Google does not host their image.

## Tests

```
python -m pytest
```

## License

Code: MIT, see `LICENSE`. The images are not part of this repository and remain Google's.

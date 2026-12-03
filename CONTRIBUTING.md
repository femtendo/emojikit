# Contributing

Two things are welcome: fixing a description that does not match its picture, and adding combos to groups (a mood, or a new tag of your own).
Neither needs a model, an API key or anything beyond Python.

## Fix a description

1. `python scripts/review_page.py`, then open `review/index.html`.
2. Look through the **high risk** tab (or search for a combo you know). Press **right** if the description
   matches the picture. Press **wrong** and type what is really drawn if it does not.
3. Press **export reviews**. You get a `reviews.jsonl` file with one line per combo you marked:

   ```
   {"k": "1f35b_1f9ec", "ok": true}
   {"k": "1f4da_1f4fa", "d": "A retro television sitting in an open book."}
   ```

   `ok` confirms the existing description. `d` replaces it. A wrong mark with no fix is left out, because
   there is nothing to apply.
4. Add those lines to `data/reviews.jsonl`, run `python scripts/build_index.py` and `python -m pytest`, and open a
   pull request.

A good description is one line of at most 20 words, says what is actually drawn (colours, objects, how the two
emoji combine) and names a face by its expression ("anguished", "unamused") instead of "a sad face". The index
holds links to images Google hosts; do not add image files.

## Collections

1. Open the review page and type a group name in **star into**. An existing mood (`cozy`, `techy`, ...) suggests
   combos for that mood. A new name starts a group, for example `coffee-shop`.
2. Star the combos that fit. The tag filter and search also show what is already in a group, so you can see
   what is missing.
3. Press **export collections** and add the lines to `data/collections.jsonl`:

   ```
   {"k": "1f35b_1f9ec", "tag": "lab-snacks"}
   ```

4. Run `python scripts/build_index.py` and `python -m pytest`, and open a pull request.

Tag names are lowercase letters, digits and single hyphens, at most 24 characters. Pick combos whose picture
fits the tag; one line per combo and tag.

## Larger changes

The index is generated: `fetch_catalog.py`, `caption.py` and `build_index.py` rebuild it (see the README).
Reviews in `data/reviews.jsonl` are applied on top every time, so a fix is not lost when the index is rebuilt.

<!-- generated-by: movie-recommender/spec@0.3.0 -->
# §2 spec — Step 1: load and explore MovieLens 100K

Accepted intent: [intent.md](intent.md)

Written against `main` at `abd1aa0`. §1 (`blocked_by`) is **not merged yet**:
this spec relies on what §1's spec and plan decide (`config.data_dir()`, the
layer table, `tests/` layout, `needs_data` marker). Where it does, it cites
`intents/1-scaffold-python-project/spec.md` by B-number.

## Sources that apply

| Source | What it settles |
| --- | --- |
| `docs/tutor-brief.md` → Step 1 | "load `u.data` (tab-separated: user id, item id, rating 1–5, Unix timestamp); load `u.item` (pipe-separated, **latin-1 encoding**: id, title, release date, video release date, IMDb URL, then 19 genre flags); map user and item ids to contiguous indices starting at 0, and return dataframes plus a genre matrix (items × 19)." |
| `docs/tutor-brief.md` → Step 1, explore | "number of users, items and ratings; sparsity; rating distribution; the share of ratings going to the top 10% most popular items" in `notes/data.md`. Checkpoint: "943 users, 1,682 items, 100,000 ratings. One pytest test checks the indices are contiguous." |
| `intents/1-scaffold-python-project/spec.md` B5, B8, B4 | `data_dir()`; layers (`config` < pure core < I/O and orchestration, with `data` in the I/O layer); `needs_data` skip. |
| `src/movie_recommender/data.py` (on `main`) | Existing `load_ratings`, `load_items`, `load_data` (the last returns `(ratings, items)`; `load_items` already reads `u.genre` for the 19 flag names and uses `usecols` and `latin-1`). |
| The dataset files, read at `data/ml-100k/` | `u.genre`: 19 lines `name|id`, ids 0–18, first is `unknown`; `u.item`: 1,682 lines of 24 `|`-separated fields; `u.data`: tab-separated, 4 fields. |
| `intents/2-…/intent.md` → Constraints | no real data committed; tests on synthetic fixtures; no new dependency. |

## Behaviour

**Loading (I/O layer, `data.py`)**

- **B1.** `load_ratings(path)` reads `u.data` (tab-separated, no header) into
  a dataframe with columns `user_id`, `item_id`, `rating`, `timestamp`, all
  integers (original MovieLens ids).
- **B2.** `load_genres(path)` reads `u.genre` and returns the 19 genre names in
  file order (position = genre id).
- **B3.** `load_items(path, genre_names)` reads `u.item` as `latin-1` and
  returns a dataframe with columns `item_id`, `title`, `release_date`
  (a datetime, `NaT` when blank) and one 0/1 column per genre name, in
  `genre_names` order. The video-release-date and IMDb-URL columns are not
  kept.
- **B4.** Each loader takes an explicit path; `load_dataset(directory=None)`
  resolves `u.data`, `u.item` and `u.genre` under `directory` (default
  `data_dir()` from §1) and returns a `Dataset` (B5). No other function
  touches the file system. A missing file raises the standard
  `FileNotFoundError`.

**Reindexing (pure, no file access)**

- **B5.** `build_dataset(ratings, items, genre_names)` returns a frozen
  dataclass `Dataset` with:
  - `ratings`: dataframe with columns `user_idx`, `item_idx`, `rating`,
    `timestamp`, one row per input rating, in the input row order;
  - `items`: the `items` dataframe re-indexed by `item_idx` (row `i` is the
    item with index `i`), keeping `item_id`, `title`, `release_date`;
  - `user_ids`: a 1-D array of the original user ids, where position = `user_idx`;
  - `item_ids`: the same for items;
  - `genre_names`: a tuple of the 19 names;
  - `genres`: a NumPy array of shape `(n_items, 19)`, dtype `uint8`, values
    0 or 1; row `i` is item `i`, column `j` is genre `j`.
  - `n_users`, `n_items`: counts (properties).
- **B6.** Indices are contiguous from 0: `user_idx` takes every value in
  `range(n_users)` and `item_idx` every value in `range(n_items)`. They are
  assigned by ascending original id, so the mapping is deterministic.
- **B7.** Users are the users that appear in `ratings`. Items are **all** items
  in `u.item`, including any with no rating, so `genres` and `items` cover the
  whole catalogue.
- **B8.** `build_dataset` raises `ValueError` (with a message naming the first
  offender) when: a rating's item id is not in `items`; a rating is outside
  1–5; a user–item pair occurs twice; `items` has a duplicate id; or an items
  genre column is missing from `genre_names` or holds a value other than 0/1.
- **B9.** Original ids stay available: `user_ids[user_idx]` and
  `item_ids[item_idx]` map back, and a round trip over all ratings returns
  the input `user_id` and `item_id` columns.

**Exploration**

- **B10.** `summarize(dataset)` (pure, in `stats.py`) returns a dataclass
  `DataSummary` with: `n_users`, `n_items`, `n_ratings`; `sparsity`
  (= `1 − n_ratings / (n_users × n_items)`); `rating_counts`: mapping rating
  1…5 → count; `top_decile_share`: the share of all ratings that go to the
  `ceil(0.10 × n_items)` items with the most ratings; `unrated_items`: items
  with zero ratings. Ties for popularity are broken by lower `item_idx`
  (determines which items fall into the top decile).
- **B11.** `render_markdown(summary)` (pure, in `stats.py`) returns the
  Markdown block for `notes/data.md`: a table of the counts, the sparsity as
  a percentage with 2 decimals, the rating distribution (count and percent
  per rating) and the top-decile share as a percentage with 1 decimal.
- **B12.** `python -m movie_recommender.explore` (module `explore.py`, I/O
  layer) loads the dataset, prints the Markdown of B11 to standard output
  and, with `--write <path>`, writes it between the markers
  `<!-- explore:begin -->` and `<!-- explore:end -->` in that file,
  leaving the text outside the markers untouched (and creating the file with
  the markers if it does not exist).
- **B13.** `notes/data.md` is committed: the generated block, plus a short
  hand-written paragraph under it that interprets the numbers for the
  interview (the long tail and why popularity is a strong baseline), citing
  only numbers present in the block.

## Interpretations

- **I1.** "Top 10% most popular items": 10% of the **catalogue** (1,682 items,
  so `ceil(168.2)` = 169 items), ranked by rating count with ties broken by
  lower `item_idx`; the share is of all ratings. Code comment at `summarize`.
- **I2.** "Sparsity" is the share of empty cells in the 943 × 1,682 user–item
  matrix, `1 − ratings / (users × items)`, as the brief's "sparsity" is used
  for recommenders. Code comment at `summarize`.
- **I3.** "Return dataframes plus a genre matrix": read as the `Dataset`
  container of B5 rather than a bare tuple, so that the id mappings travel
  with the data. The existing `load_data()` tuple return is replaced by
  `load_dataset()`; `load_data` is removed (no caller exists).
- **I4.** "Map ids to contiguous indices starting at 0": by ascending original
  id (B6), not by order of first appearance. Real MovieLens ids are already
  1…943 and 1…1682, so the index is `id − 1`; the code does not rely on that.
- **I5.** The `unknown` genre (id 0) is kept as a genre column: the file lists
  it, and the matrix must have the 19 columns the brief states.
- **I6.** Original item ids are kept in `items` and `item_ids` for display and
  for joining with `u.item`'s titles; the model sees only indices.

## Acceptance criteria

- **AC1** (B1): a synthetic `u.data` with 3 users and 4 ratings loads into the
  four named integer columns with the right values. Test: `tests/test_data.py`.
- **AC2** (B2, B3): a synthetic `u.genre` and a `latin-1` `u.item` containing a
  non-ASCII title (for example `Café`) and one blank release date load with
  the title intact, `NaT` in `release_date` and 0/1 genre columns in
  `genre_names` order. Test: `tests/test_data.py`.
- **AC3** (B5, B6, B9): on a fixture with non-contiguous original ids
  (users 5, 9, 12; items 10, 20, 30, 40), `user_idx` is exactly `{0,1,2}`,
  `item_idx` exactly `{0,…,3}`, `user_ids == [5,9,12]`, and mapping back
  recovers the original columns. Test: `tests/test_data.py`
  (the checkpoint's "indices are contiguous" test).
- **AC4** (B7): an item with no rating still has a row in `items` and in
  `genres`; `n_items` counts it. Test: `tests/test_data.py`.
- **AC5** (B5): `genres.shape == (n_items, 19)`, dtype `uint8`, and row `i`
  equals the flags of item `i` on a hand-written fixture. Test:
  `tests/test_data.py`.
- **AC6** (B8): each of the five error cases raises `ValueError` naming the
  offender. Tests: `tests/test_data.py` (one per case).
- **AC7** (B4): `load_dataset(tmp_dir)` on a fixture directory returns a
  `Dataset`; with a missing file it raises `FileNotFoundError`. Test:
  `tests/test_data.py`.
- **AC8** (B10): on a hand-computable fixture (for example 4 users, 5 items, 8
  ratings), `summarize` returns the hand-computed counts, sparsity,
  rating distribution and top-decile share (with a tie broken by lower
  index). Test: `tests/test_stats.py`.
- **AC9** (B11): `render_markdown` on that summary contains the expected
  lines (exact string compare of the table). Test: `tests/test_stats.py`.
- **AC10** (B12): `explore --write` on a fixture directory creates the file
  with markers; running it again after the text outside the markers was
  edited keeps that text and replaces only the block. Test:
  `tests/test_explore.py`.
- **AC11** (real data; `needs_data`, B1–B10): with the real files,
  `n_users == 943`, `n_items == 1682`, `n_ratings == 100_000`, `genres.shape ==
  (1682, 19)`, and indices are contiguous. Test: `tests/test_data_real.py`
  (skipped when the data is absent).
- **AC12** (B13): the generated block in `notes/data.md` equals the output of
  B11 on the real data. Test: `tests/test_data_real.py` (`needs_data`); the
  paragraph below the block is checked in review (pass 6: every number quoted
  is in the block).

## Non-functional

- **Boundaries:** `data.py` and `explore.py` are in the I/O layer; `stats.py`
  is in the pure core and imports no file-system or `data` module (it takes a
  `Dataset` by duck type, by annotation under `TYPE_CHECKING` only — no
  import at run time). `docs/architecture.md` principles 1–2 and the layer
  checker's table (`tests/architecture_check.py` from §1) gain `stats`
  (pure core) and `explore` (I/O).
- **Data:** MovieLens 100K is read from the gitignored `data/` folder; the
  derived numbers in `notes/data.md` are aggregate statistics, not user data.
  Fixtures are synthetic.
- **Model use:** none.
- **Autonomy:** the implementer changes `data.py` and adds the files listed;
  no other module. No new dependency: pandas and NumPy are already declared.

## Out of scope

- The time split, the "relevant item" definition and cold-user handling (§3).
- Item-title parsing for years, genre string labels per item, or text
  cleaning.
- Plots (the brief asks for numbers in `notes/data.md`, not charts).
- Caching or serialising the loaded data.

## Assumptions I made

- `Dataset` holds both frames and arrays, defined in `data.py` (the I/O
  layer). Later pure modules (`split`, `metrics`, …) take plain dataframes,
  arrays and tensors and do not import it.
- `genres` is `uint8`, not `float32` or `bool`; later steps convert.
- `release_date` is parsed to a datetime with day-month-year (`%d-%b-%Y`);
  an unparsable non-blank value raises `ValueError` rather than becoming
  `NaT` silently.
- `explore.py` is a new module (a one-sentence job: print and write the data
  summary), kept apart from `data.py` so that the loader does not grow a CLI.
- A live check is not owed: nothing here is a runtime path §1 names
  (`train.py`, `coldstart.py`, a `__main__.py` or a `main()` entry in
  `src/`); `explore.py` has a `main()`, so **§1's rule would make it a live-check
  path** — the review may decide that running the command once on the real
  data is the check. This is for the owner to confirm at the spec stop.
- In a worktree `data/` is absent: the `needs_data` tests skip there unless
  `MOVIELENS_DIR` points at the main checkout's `data/ml-100k`.

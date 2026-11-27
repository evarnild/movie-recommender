<!-- generated-by: movie-recommender/build-plan@0.3.0 -->
# §2 plan — Step 1: load and explore MovieLens 100K

Intent: [intent.md](intent.md) · Spec: [spec.md](spec.md)

Approved before any code exists. If the plan turns out wrong mid-execution,
stop, fix the plan, and re-approve — don't push through.

## Goal

Replace the partial loaders in `data.py` with tested ones that return a
reindexed `Dataset` (ratings with contiguous `user_idx`/`item_idx`, items,
id arrays, a 1,682 × 19 `uint8` genre matrix), add a pure `stats.py` and an
`explore.py` entry point that produce `notes/data.md`, and prove the 943 /
1,682 / 100,000 checkpoint with a `needs_data` test. This is every outcome
bullet of the intent and B1–B13 of the spec.

## Risks

- **§1's `tests/test_data_paths.py` pins the old loader API.** It calls
  `load_ratings()` and `load_items()` with no argument and asserts they read
  `MOVIELENS_DIR`. §2's B4 gives the loaders an explicit path, so that test
  breaks by design. Replace it in the same commit as the loader change with an
  equivalent for the new API: `load_dataset()` with `MOVIELENS_DIR` set to a
  `tmp_path` fixture directory returns that data (same path-wiring proof for
  `u.data`, `u.genre` and `u.item`: the round-1 mutants D1b, D2, D3 on
  `load_dataset` must still be killed). The assertions are carried over, not
  weakened; say so in Progress.
- **§1 merged (re-read 2026-11-27 on `main` at `c205da0`):** the §1 items
  below were re-read there and replace the earlier branch citations.
- **The layer checker walks every import node**, including those under
  `if TYPE_CHECKING:`. A `stats.py` that imports `data` for an annotation
  would fail it. Use a structural `typing.Protocol` in `stats.py` instead
  (see Assumptions).
- **Tests that pass whatever the code does:** contiguity checked only on
  real ids 1…n (where `idx = id − 1` holds anyway). Fixtures therefore use
  non-contiguous ids (AC3) and a user/item with unsorted input order.
- **Silent coercion:** pandas turns bad values into `NaN` or `float`. Loaders
  and `build_dataset` must check dtype and range and raise (B8), and tests
  assert the exception *and* its message names the offender.
- **latin-1:** a fixture written as UTF-8 would pass for ASCII titles. The
  fixture writes a `Café` title encoded as latin-1 so a wrong decode fails.
- **Numbers in prose:** `notes/data.md` quotes numbers; the generated block
  is compared with the code's output (AC12). The hand-written paragraph may
  quote only numbers present in the block.
- **Ruff `B`/`UP`/`E` on pandas-heavy code** (long lines, unused imports).
  Fix code; no `noqa`.
- **Reading `data/` in a worktree:** it is absent; `needs_data` tests skip.
  The implementer sets `MOVIELENS_DIR` to the main checkout's data (read-only)
  to run them once.

## Verified against the codebase

Re-read on `main` at `c205da0` (§1 merged as `698578b`; this section was
refreshed after the merge, replacing the earlier readings on the unmerged
branch):

- `src/movie_recommender/data.py:7-14,17-31,34-37,40-` — `load_ratings()`
  (reads `data_dir() / "u.data"`, `names=[user_id,item_id,rating,timestamp]`),
  `load_items()` (reads `u.genre` for the 19 names and `u.item` with `usecols`
  of 22 columns and `encoding="latin-1"`), `load_data()` returning
  `(ratings, items)`, and a `main()` at line 40. Imports `data_dir` from
  `config` (line 4). This is what §2 reshapes.
- `tests/test_data_paths.py` (§1) — `test_loaders_read_from_data_dir` calls
  `load_ratings()` and `load_items()` without arguments (see Risks).
- `src/movie_recommender/__init__.py` (`main`) — a `main()` greeting; the
  console script `movie-recommender = "movie_recommender:main"` in
  `pyproject.toml`. Untouched.
- `data/ml-100k/u.genre` — 19 lines `name|id` (`unknown|0` … `Western|18`);
  `u.item` — 1,682 lines, 24 `|` fields; `u.data` — 4 tab fields; all read
  with shell tools on `main`'s checkout.
- `src/movie_recommender/config.py:1-12` — `data_dir()` returns
  `MOVIELENS_DIR` if set, else `<repo>/data/ml-100k`; imports `os`, `pathlib`.
- `tests/conftest.py:1-25` — `pytest_collection_modifyitems` skips
  `needs_data` items (found by `get_closest_marker`) when
  `data_dir()/"u.data"` is not a file, reason `"MovieLens 100K not found"`,
  plus the guard that fails loudly if the hook skips anything else.
- `tests/architecture_check.py` (top of file) — `LAYERS` = `config`,
  `pure` (`split, metrics, baseline, rerank, model`), `io` (`data, train,
  coldstart`); `ALLOWED_PROJECT` pure → `{config, pure}`, io → `{config, pure}`;
  `FORBIDDEN_EXTERNAL` includes `os`, `pathlib`; a module missing from the
  table fails (`"not in the layer table"`).
- `docs/architecture.md:34-36` — the three `Modules (layer …)` lines the
  doc/checker consistency test parses.
- `pyproject.toml` — ruff `E,F,I,B,UP`, line length 100; pytest
  `testpaths = ["tests"]`, `addopts = "-p pytester"`, marker `needs_data`.
- `tests/` today: `architecture_check.py`, `conftest.py`,
  `test_architecture.py`, `test_config.py`, `test_conftest_skip.py`,
  `test_data_paths.py`, `test_data_present.py`.
- `pandas` 3.x, `numpy` 2.x per `uv.lock` (declared in `pyproject.toml`).
  No new dependency.

## Where this goes

- **Modules touched:** `src/movie_recommender/data.py` (rewritten: loaders,
  `Dataset`, `build_dataset`, `load_dataset`; its own `main()` removed),
  `tests/architecture_check.py` and `docs/architecture.md` (add `stats` to
  pure, `explore` to io — principle 12), `tests/test_data_paths.py`
  (re-pointed at `load_dataset`).
- **New modules:**
  - `src/movie_recommender/stats.py` — pure core: dataset summary and its
    Markdown rendering.
  - `src/movie_recommender/explore.py` — I/O layer: the `python -m
    movie_recommender.explore` command that prints or writes the summary.
  - `tests/test_data.py`, `tests/test_stats.py`, `tests/test_explore.py`,
    `tests/test_data_real.py` (`needs_data`), and a small shared fixture
    helper in `tests/conftest.py` or `tests/fixtures.py` that writes a
    synthetic MovieLens directory.
  - `notes/data.md`.
- **Why there:** loading touches the file system, so `data` (io layer) owns
  it (principles 1–3); counting and rendering are pure so they are testable
  without I/O (principle 9) and live in `stats`, not in `data`; the CLI sits
  in its own module so the loader does not grow a CLI (principle 6). The
  hand-offs to later steps (`split`, `metrics`) pass dataframes and arrays,
  so pure modules never import `data`.
- **Budget lines:** None.

## Subtasks

Each ends with `npm run verify` green and a commit `§2: <what>`.

1. **Fixture helper** that writes a tiny synthetic MovieLens directory
   (`u.data`, `u.item` in latin-1 with `Café` and a blank date, `u.genre`
   with 19 names), with non-contiguous ids. Used by the later tests.
2. **Loaders** (B1–B4): tests first (`test_data.py`: AC1, AC2, AC7), then
   `load_ratings`, `load_genres`, `load_items`, with integer dtypes and a
   `ValueError` for an unparsable release date.
3. **`Dataset` and `build_dataset`** (B5–B9): tests first (AC3, AC4, AC5,
   AC6, the original-id round trip), then the implementation; `load_dataset`
   combining them (AC7); remove `load_data` and `main()` from `data.py`;
   replace `tests/test_data_paths.py::test_loaders_read_from_data_dir` with
   its `load_dataset()` equivalent (Risks), in the same commit.
4. **`stats.py`** (B10, B11): tests first (`test_stats.py`: AC8, AC9), then
   `DataSummary`, `summarize`, `render_markdown`, with the I1 and I2 code
   comments. `summarize` accepts a `Protocol` with `ratings`, `n_users`,
   `n_items`.
5. **`explore.py`** (B12): tests first (`test_explore.py`: AC10), then the
   module with `--write`; register `stats` and `explore` in the layer table
   and in `docs/architecture.md`.
6. **Real-data test and notes** (B13, AC11, AC12): `tests/test_data_real.py`
   (`needs_data`), run once with `MOVIELENS_DIR` set to the main checkout's
   data; run `python -m movie_recommender.explore --write notes/data.md`;
   add the interpretation paragraph below the block, quoting only numbers in
   the block.

## Tests

| Behaviour | Test that fails if the line is mutated |
| --- | --- |
| B1 columns, dtypes | AC1: assert column names and `int64` dtypes and the values |
| B2 genre order | AC2: genre names equal the fixture's order (a sorted result fails) |
| B3 latin-1, `NaT`, flag columns | AC2: `Café` intact; `NaT` for the blank date; flag columns equal fixture |
| B3 bad date | `ValueError` test for a non-blank unparsable date |
| B4 missing file | AC7: `FileNotFoundError` |
| B5 shapes, dtypes, order | AC3/AC5: row order of ratings equals input; `genres` dtype `uint8`, shape; row i is item i |
| B6 contiguity and order | AC3: indices are exactly `range(n)`, sorted by original id, with ids 5, 9, 12 fed in a shuffled order |
| B7 unrated items kept | AC4: `n_items` counts the unrated item and `genres` has its row |
| B8 five errors | AC6: one test per case, asserting the message contains the offending id |
| B9 round trip | AC3: `user_ids[user_idx]` equals the input `user_id` column |
| B10 numbers | AC8: hand-computed counts, sparsity, distribution, top-decile share incl. a tie |
| B10 decile size | AC8 also asserts the `ceil` (fixture with 12 items → 2 items, not 1) |
| B11 text | AC9: exact string compare |
| B12 write/markers | AC10: create, replace-only-block, text outside kept |
| B13 / AC11 / AC12 | `test_data_real.py` with the real files |
| layering | §1's `test_architecture` over the real tree (now including `stats`, `explore`) |

Network and model calls: none.

## Validation

- `npm run verify` green.
- `npm run check:intent` PASS.
- With `MOVIELENS_DIR` set to the real data: `uv run pytest -q` passes
  including `needs_data` tests (not skipped).
- Live check: `explore.py` has a `main()` entry, so `REVIEW-POLICY.md`
  rule 1 (as rewritten by §1) names it. Owner steps: from the main checkout
  after merge, `uv run python -m movie_recommender.explore` and compare the
  printed block with `notes/data.md`; you should see 943 users, 1,682 items,
  100,000 ratings.

## Assumptions I made

- `stats.summarize` takes a structural `Protocol` (`ratings`, `n_users`,
  `n_items`) instead of a `TYPE_CHECKING` import of `Dataset`, because the
  layer checker walks every import node, including guarded ones. This keeps
  the spec's `summarize(dataset)` call shape.
- The fixture helper lives in `tests/` (a `fixtures.py` module or fixtures
  in `conftest.py`), not in `src/`.
- `release_date` is parsed with `pd.to_datetime(..., format="%d-%b-%Y",
  errors="raise")` after treating blank as missing.
- `Dataset` is `@dataclass(frozen=True)`; its arrays are not made read-only.
- `load_dataset(directory=None)`; with `None` it calls `data_dir()`.
- The interpretation paragraph in `notes/data.md` is hand-written by the
  implementer from the generated numbers and reviewed by the owner.

## Progress

<!-- The implementer appends here, one entry per phase: date, commits, what
shipped, test counts, anything that diverged from the plan. Nothing above
this line is the implementer's to edit. -->

### Phase 1 (2026-11-27): subtasks 1-6

Commits: `45ab83e` (fixtures, loaders, `Dataset`, `build_dataset`,
`load_dataset`; `tests/test_data_paths.py` replaced by
`test_load_dataset_reads_from_data_dir` in `tests/test_data.py`, same
assertions carried over, none weakened, plus a missing-file test per file), the
stats/explore/layer-table commit, and the real-data test and `notes/data.md`
commit (`git log` has the hashes).

Shipped: B1-B13. `tests/fixtures.py` (non-contiguous ids, shuffled order, a
latin-1 `Café` title, a blank date, an unrated item), `test_data.py`,
`test_stats.py`, `test_explore.py`, `test_data_real.py` (`needs_data`),
`notes/data.md` (block generated, paragraph hand-written, quoting only numbers
in the block). `stats.py` uses a `Protocol` and does not import `data`.

Tests: `npm run verify` 77 passed, 3 skipped (needs_data, data absent); with
`MOVIELENS_DIR` at the main checkout's data: 80 passed, 0 skipped
(943 / 1,682 / 100,000 confirmed).

Divergences from the plan:
- `explore` (io) must import `data` (io), which the layer table forbids
  (io -> io). Recorded as an exception in `docs/architecture.md` ("Recorded
  exceptions") and as `ALLOWED_EXCEPTIONS = {("explore", "data")}` in
  `tests/architecture_check.py`; tests added that other io -> io imports, and
  `stats` -> `data` (plain or under `TYPE_CHECKING`), still fail.
- `DataSummary` gained `top_decile_items` (the decile size, shown in the table
  and asserted for the ceil rule).
- `summarize` raises `ValueError` on an empty ratings frame.
- The decile size uses integer ceil, (exact for any n).
- Mutants run (all killed except two equivalent ones): u.data, u.genre and
  u.item path swaps (D1b, D2, D3), latin-1 -> utf-8, unsorted ids, items sorted
  by title, rating range, genre dtype, default dir, floor decile, sparsity
  sign, splice newline. Survivor: stable -> quicksort tie-break in `summarize`
  (equivalent: the share is the same whichever tied item is picked).

### Phase 2 (2026-11-27): review round 1 rework

Commits: the `§2: rework r1: ...` commit (module map, tests, wording, README)
and this Progress entry. The recorded exception `("explore", "data")` is kept
as is (owner's choice).

Shipped: CLAUDE.md module map lists `stats` and `explore` and names the one
exception; S10 test (a rating value never given counts 0); D17 and D38 tests
(float `user_id`, `item_id`, `rating`, `timestamp` in ratings and float
`item_id` in items raise `ValueError` naming the column); E11 (no `\r\n` in the
written file); the false float-`ceil` claim removed (here and in the code and
test comments); the two tie tests renamed to claim only that the share is the
same whichever tied item is taken; README command line for `explore --write`.

Tests: `npm run verify` 83 passed, 3 skipped (data absent).

Mutants (each fails now): S10 `get(r, 1)` fails
`test_rating_value_never_given_counts_zero`; D17 `if False:` fails
`test_error_float_items_item_id`; D38 `for column in ["rating"]` fails
`test_error_float_ratings_column[user_id]`, `[item_id]`, `[timestamp]`; E11
dropping `newline="\n"` fails `test_write_creates_file_with_markers`.

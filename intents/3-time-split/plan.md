<!-- generated-by: movie-recommender/build-plan@0.3.0 -->
# §3 plan — Step 2: time-based train/validation/test split

Intent: [intent.md](intent.md) · Spec: [spec.md](spec.md)

Approved before any code exists. If the plan turns out wrong mid-execution,
stop, fix the plan, and re-approve — don't push through.

## Goal

Add a pure `split.py` (`time_split`, `evaluation_set`, `render_split_markdown`,
`RELEVANT_MIN_RATING`), a `--split` mode in §2's `explore.py`, and
`notes/split.md` with the real period sizes and the cold-start counts. This is
every outcome bullet of the intent and B1–B11 of the spec.

## Risks

- **§2 merged (re-read 2026-11-27 on `main` at `5e704c9`).** The items below
  were re-read there, replacing the earlier citations from §2's spec.
- **`explore.py`'s marker writer is hard-wired to the data block.**
  `splice_block(text, block)` and `write_block(path, block)` use the module
  constants `BEGIN` and `END` (`<!-- explore:begin/end -->`). The split block
  needs its own markers (spec B10), so the two functions take the markers as
  parameters with the current constants as defaults. That is a
  behaviour-preserving change to §2's code: every existing `test_explore.py`
  case must stay green **unchanged**, and the new `--split` cases prove the
  second marker pair. Do not copy the writer (principle 5).
- **`--split` and `--write` interplay.** `main()` today prints the data block
  and, with `--write`, writes it. With `--split` it prints and writes the
  split block **instead** of the data block (spec B10: "without `--split` the
  command behaves as §2 specified"); the two modes never write each other's
  markers.
- **Off-by-one in the cut positions.** `ceil(frac × n) − 1`, with floating
  point (`0.8 × 10 = 8.000000000000002`-style surprises). Compute with
  integers or `round` guarded by a test (AC3 on n = 10, plus n = 20 and a
  case where `frac × n` is just over an integer).
- **Tests that pass whatever the code does:** a fixture of distinct, already
  sorted timestamps hides ties and ordering bugs. Fixtures use shuffled
  input, tied timestamps at a cut and a cold user and item (AC1–AC3, AC6).
- **Counts that look right by coincidence.** The nine counts of B8 must each
  have a distinct hand-computed value in the fixture (no two equal), and each
  is asserted on its own line.
- **Pandas 3 semantics:** copy-on-write and the string dtype change some
  idioms; boolean masks and `.isin` on integer columns only.
- **Numbers in prose:** `notes/split.md` quotes numbers; the generated block
  is compared to the code's output (AC11).
- **Ruff `E,F,I,B,UP`**: fix code, no suppressions.
- **`data/` absent in the worktree:** `needs_data` tests skip there; the
  implementer sets `MOVIELENS_DIR` to the main checkout's data (read-only)
  once.

## Verified against the codebase

Re-read on `main` at `5e704c9` (§1 and §2 merged):

- `docs/architecture.md:34-36` and the `Modules (layer …)` lines — `split`
  is registered as pure core, `stats` as pure core and `explore` as io (the
  last two added by §2); no layer edit is needed for `split`.
  `docs/architecture.md:87` records the one exception, `explore` (io)
  imports `data` (io); `explore` importing the pure `split` is allowed.
- `tests/architecture_check.py` (top of file) — `LAYERS`, pure → `{config,
  pure}`, `ALLOWED_EXCEPTIONS = {("explore", "data")}` (line 26),
  `FORBIDDEN_EXTERNAL` includes `os` and `pathlib`: `split.py` must import
  only pandas, NumPy, dataclasses, `math`, typing; it must not import `stats`
  needlessly or `data`.
- `tests/conftest.py:1-25`, `pyproject.toml` — `needs_data` marker and skip
  logic; `testpaths = ["tests"]`; ruff `E,F,I,B,UP`, line length 100.
- `src/movie_recommender/` today: `__init__.py`, `config.py`, `data.py`,
  `stats.py`, `explore.py`; `split.py` does not exist.
- `src/movie_recommender/data.py:21-38` — frozen `Dataset` with `ratings`
  (columns `user_idx`, `item_idx`, `rating`, `timestamp`, input row order),
  `items`, `user_ids`, `item_ids`, `genre_names`, `genres`, and the
  properties `n_users`, `n_items`; `data.py:144` `load_dataset(directory=None)`
  returns it.
- `src/movie_recommender/explore.py:13-14,17-39,42-` — `BEGIN`, `END`,
  `splice_block(text, block)`, `write_block(path, block)` (`newline="\n"`)
  and `main(argv)` with `--write`; it prints
  `render_markdown(summarize(load_dataset()))`.
- `src/movie_recommender/stats.py:16` — a `typing.Protocol` `_Rated`
  (structural, no import of `data`): the model for `split.py`'s inputs.
- `tests/fixtures.py:32,36` — `flags(...)` and `write_movielens(folder,
  ratings, items, genres)` write a synthetic MovieLens folder; reuse it for
  the `explore --split` tests. `tests/test_explore.py:9-60` — the existing
  `block` fixture and the marker cases that must stay green unchanged.
  `tests/test_data_real.py` — the `needs_data` pattern to follow for
  `test_split_real.py`.
- `pandas` 3.x, `numpy` 2.x per `uv.lock`. No new dependency.

## Where this goes

- **Modules touched:** `src/movie_recommender/explore.py` (markers become
  parameters of `splice_block` and `write_block`, defaults unchanged; the
  `--split` flag and its report); no change to `docs/architecture.md` or
  `tests/architecture_check.py` (`split` is already registered, and
  `explore` importing `split` goes downward).
- **New modules:**
  - `src/movie_recommender/split.py` — pure core: the time split, the
    per-period evaluation sets and their Markdown report.
  - `tests/test_split.py`, `tests/test_split_real.py` (`needs_data`);
    `tests/test_explore.py` gains the `--split` cases.
  - `notes/split.md`.
- **Why there:** the split and the relevance rule are logic with no I/O, so
  they belong in the pure core (principles 1, 3, 9) and `split` is already in
  that layer's list. File access and the command line stay in `explore.py`
  (I/O layer). The markers writer is reused from §2 by parameterising it, not
  duplicated (principle 5). `RELEVANT_MIN_RATING` is defined once in `split.py`
  (principle 4); later metrics import it from there.
- **Budget lines:** None.

## Subtasks

Each ends with `npm run verify` green and a commit `§3: <what>`.

1. **`time_split`** (B1–B5): tests first (`test_split.py`: AC1–AC5), then the
   function, with the I1 code comment. Include a case that shuffles the input.
2. **`evaluation_set`** (B6–B8): tests first with the hand-built fixture
   (AC6, AC7), then `RELEVANT_MIN_RATING`, `EvalSet` and the function, with
   the I2–I4 code comments.
3. **`render_split_markdown`** (B9): test first (AC8, exact string), then the
   function.
4. **`explore --split`** (B10): first parameterise `splice_block` and
   `write_block` with the markers (existing `test_explore.py` cases unchanged
   and green), then tests first (`test_explore.py`: AC9), then the flag with
   the `split` markers, built on `tests/fixtures.py`'s `write_movielens`.
5. **Real data and notes** (B11, AC10, AC11): `tests/test_split_real.py`
   (`needs_data`), run once with `MOVIELENS_DIR` set to the main checkout's
   data; generate `notes/split.md` with `explore --split --write`; add the
   interpretation paragraph, quoting only numbers in the block; check AC12 via
   the architecture test.

## Tests

| Behaviour | Test that fails if the line is mutated |
| --- | --- |
| B1 partition, order | AC1: sizes 16/2/2, disjoint, union = input, order kept per period |
| B2 cut value and `≤` side | AC1/AC2: a tied timestamp at `t_train` stays in train; at `t_val` stays in val |
| B2 order independence | AC2: shuffled input gives the same sets |
| B2 position formula | AC3: n = 10 gives 8/1/1; n = 20 gives 16/2/2; a case where float `frac × n` is just above an integer |
| B3 strict separation | AC1: `<` assertions, not `≤` |
| B4 errors | AC4: four `ValueError` cases, message text asserted |
| B5 global indices | AC5: indices unchanged in each period |
| B6 threshold | AC6: rating 3 excluded, 4 included, 5 included |
| B7 cold dropping | AC6: cold user row and cold item row absent from `relevant`; dedup and sort asserted |
| B7 `users` | AC6: only users with a relevant row left |
| B8 nine counts | AC7: one assertion per count, distinct values |
| B9 text | AC8: exact string compare |
| B10 flag and markers | AC9: create, replace-only-block, text outside kept, no split block without the flag |
| B1–B3 on real data | AC10: sums to 100,000; strictly ordered; shares ≥ 80/10/10 |
| B11 | AC11: block equals generated output |
| layering | AC12: §1's `test_architecture` over the real tree |

Network and model calls: none.

## Validation

- `npm run verify` green.
- `npm run check:intent` PASS.
- With `MOVIELENS_DIR` set to the real data: `uv run pytest -q` passes
  with the `needs_data` tests running.
- Live check: `explore.py` has a `main()` entry (`REVIEW-POLICY.md` live
  checks, rule 1). Owner steps, from the main checkout after merge:
  `uv run python -m movie_recommender.explore --split` and compare the
  printed block with `notes/split.md`; you should see the three periods
  summing to 100,000 ratings with strictly increasing date ranges.

## Assumptions I made

- `time_split` computes cut positions with integer arithmetic
  (`-(-num // den)`-style ceil on rational fractions via `fractions.Fraction`
  or `round(frac * n, 9)`), whichever the tests in AC3 force; the plan does
  not fix the technique.
- `Split` and `EvalSet` are frozen dataclasses; the dataframes inside are not
  copied defensively.
- If §2 made its marker writer private to `explore.py`, it may be made
  importable within `explore.py` only (same module); `split.py` never writes
  files.
- The interpretation paragraph in `notes/split.md` is hand-written by the
  implementer from the generated numbers and reviewed by the owner.

## Progress

<!-- The implementer appends here, one entry per phase: date, commits, what
shipped, test counts, anything that diverged from the plan. Nothing above
this line is the implementer's to edit. -->

### 2026-11-27: build (all five subtasks)

- Commits: bc767d4 `time_split`; (evaluation_set, then render, then explore `--split`, see `git log`); final commit adds the real-data test and `notes/split.md`.
- Shipped: `split.py` (pure; `time_split` with exact `Fraction` cut positions, `evaluation_set`, `RELEVANT_MIN_RATING`, `render_split_markdown`), `explore --split` (`splice_block`/`write_block` take the markers as parameters, defaults unchanged, existing cases untouched), `tests/test_split.py`, `tests/test_split_real.py`, `notes/split.md`.
- Tests: 107 passed, 6 skipped in the worktree without data; 113 passed with `MOVIELENS_DIR` set to the main checkout's data. `check:intent` and `verify` green.
- Divergence: spec B3 and AC10 say each period holds at least its requested share. That is false for validation: when ties push the train cut later, validation shrinks (real data: 80,003 / 9,997 / 10,000). It holds for train and test, and for train + val >= 90%. `test_split_real.py` asserts those three, not val >= 10,000. The spec needs an amendment (owner's call); the code follows B2, which is unaffected.
- The fixture for `test_explore.py` uses 20 ratings (the 5-row default fixture cannot give three non-empty periods).

### 2026-11-27: review round 1 rework

- Commit: `�3: rework r1: exact-arithmetic test, distinct render counts, split-marker tests, docs` (see `git log`).
- Shipped: exact-arithmetic test now uses 0.1 + 0.2 (sizes 1, 2, 7) and the false float comments are corrected; AC10 real test asserts only the amended AC10 (the test >= 10,000 line is gone); I1 docstring says train and train + validation keep their share, validation and test can be smaller; non-default marker tests in `test_explore.py` (only-split-markers file replaced, lone and doubled begin raise); AC7 fixture has three more rows (16 ratings, 9 cold ratings, item 16 cold twice, all nine counts distinct) and a second render test with distinct counts for validation and test; boundary cases train_frac 1.0 and val_frac 0.0; second row at the t_val timestamp; README documents `--split`.
- Tests: 113 passed, 6 skipped without data (was 107 passed, 6 skipped).
- Mutants, each run on the full `uv run pytest -q -x` without `MOVIELENS_DIR` and restored by copy: S41a, S38a, S38b, X22, X23, S111, S151, the nine render-row neighbour swaps (stand-ins for S129, S130, S132-S138) and the "Users scored" swap all FAIL now (first failing tests: S41a test_checkpoint_sizes_order_and_partition, S38a/S38b test_bad_fractions, X22 test_split_write_replaces_block_in_file_with_only_split_markers, X23 test_broken_split_markers_raise, S111 test_counts_each_on_its_own_line, render mutants test_render_with_distinct_counts_per_period or test_render_split_markdown_exact).
- Divergence: none. The render mutants were written by me as field swaps on each table row, not the reviewer's exact lines.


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

- **Built on an unmerged base.** §2 (`blocked_by`) is being implemented now:
  this plan relies on `Dataset.ratings` columns (§2 spec B5), `explore.py`
  and its marker writer (§2 spec B12), `stats.py`, and the layer table lines
  §2 extends in `docs/architecture.md` and `tests/architecture_check.py`.
  **Re-read every item below on `main` after §2 merges, before the
  implementer starts, and revise this plan if any moved.** If §2's marker
  writer is private to `explore.py`, reuse it (do not copy it).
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

Re-read on `main` at `846a7bc` (§2 **not merged**; §2 items are cited from
its spec and must be re-read after the merge):

- `docs/architecture.md:34-36` — `Modules (layer pure): split, metrics,
  baseline, rerank, model`: `split` is already registered as pure core; no
  layer edit is needed for it. (§2 adds `stats` to pure and `explore` to io.)
- `tests/architecture_check.py` (top of file) — `LAYERS` with the same
  three layers; pure → `{config, pure}`; `FORBIDDEN_EXTERNAL` includes `os`
  and `pathlib`: `split.py` must import only pandas, NumPy, dataclasses,
  `math`, typing.
- `tests/conftest.py:1-25`, `pyproject.toml` — `needs_data` marker and skip
  logic; `testpaths = ["tests"]`; ruff `E,F,I,B,UP`, line length 100.
- `src/movie_recommender/` today: `__init__.py`, `config.py`, `data.py` only;
  `split.py` does not exist.
- `intents/2-load-explore-data/spec.md` B5 (`Dataset.ratings` columns
  `user_idx`, `item_idx`, `rating`, `timestamp`; `n_users`, `n_items`) and
  B12 (`explore.py` flags and `<!-- explore:begin/end -->` writer) — **to
  re-read as code after §2 merges**.
- `pandas` 3.x, `numpy` 2.x per `uv.lock`. No new dependency.

## Where this goes

- **Modules touched:** `src/movie_recommender/explore.py` (from §2: the
  `--split` flag and its report), `docs/architecture.md` only if §2 left
  `explore` or `split` out of a `Modules` line (expected: no change).
- **New modules:**
  - `src/movie_recommender/split.py` — pure core: the time split, the
    per-period evaluation sets and their Markdown report.
  - `tests/test_split.py`, `tests/test_split_real.py` (`needs_data`);
    `tests/test_explore.py` gains the `--split` cases.
  - `notes/split.md`.
- **Why there:** the split and the relevance rule are logic with no I/O, so
  they belong in the pure core (principles 1, 3, 9) and `split` is already in
  that layer's list. File access and the command line stay in `explore.py`
  (I/O layer). The markers writer is reused from §2, not duplicated
  (principle 5). `RELEVANT_MIN_RATING` is defined once in `split.py`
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
4. **`explore --split`** (B10): tests first (`test_explore.py`: AC9), then the
   flag, reusing §2's marker writer with the `split` markers.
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

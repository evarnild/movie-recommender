<!-- generated-by: movie-recommender/build-plan@0.3.0 -->
# §4 plan — Step 3: evaluation metrics and popularity baseline

Intent: [intent.md](intent.md) · Spec: [spec.md](spec.md)

Approved before any code exists. If the plan turns out wrong mid-execution,
stop, fix the plan, and re-approve — don't push through.

## Goal

Add the pure `metrics.py` (`recall_at_k`, `ndcg_at_k`, `intra_list_diversity`,
`popularity_share`, `evaluate`, `relevant_by_user`, `top_decile_items`,
`render_results_markdown`) and `baseline.py` (`popularity_ranking`,
`recommend_popular`), an `explore --baseline` mode, and `notes/results.md`
with the popularity baseline on validation at k = 10. This is every outcome
bullet of the intent and B1–B12 of the spec.

## Risks

- **§3 merged (re-read 2026-11-27 on `main` at `f2bc1e1`).** The items below
  were re-read there as code, replacing the earlier citations from §3's spec
  and plan.
- **`explore.main` is a two-way `if args.split` today.** It picks the block
  and the marker pair in one `if/else` (`explore.py:46-`). A third mode needs
  `--split` and `--baseline` to be mutually exclusive (argparse mutually
  exclusive group; passing both must exit with an error), the marker pair for
  the baseline (`<!-- baseline:begin/end -->`), and the existing `--split`
  and default cases must stay green **unchanged**. Keep the change small: a
  third branch, not a restructure.
- **The val `EvalSet` wiring is built in `explore.main` already** (`split =
  time_split(dataset.ratings)`, `evaluation_set(split.val, split.train)`).
  `--baseline` needs the same two objects; build them once in a small helper
  inside `explore.py` shared by `--split` and `--baseline` rather than
  repeating the lines (principle 5; §3's review noted the repetition).
- **Metric off-by-ones that a plain example hides.** Rank is 1-based in the
  NDCG discount; `k` truncates both the list and the hits; the ideal DCG uses
  `min(k, |relevant|)`. Toy examples must have hits at ranks 1 and 3 (not only
  rank 1), a list longer than `k` with a hit just beyond `k`, and a list
  shorter than `k`.
- **Tests that pass whatever the code does.** Each of the five metrics in B5
  needs its own distinct hand-computed value (no two equal) and one
  assertion per line; a fixture where all users get the same list hides
  per-user averaging bugs (use users with different lists and different
  `|relevant|`).
- **Averaging over the wrong set.** Metrics average over the users of the
  recommendation set; coverage uses the catalogue size `n_items`, not the
  number of train items. A fixture with an unrated item pins that.
- **Seen-item masking.** `recommend_popular` masks **train** items only; a
  test with a user's validation-only item must show it is still
  recommendable. A cold user (absent from train) has seen nothing.
- **Tie-breaking.** `popularity_ranking` and `top_decile_items` both break
  ties by lower `item_idx` and must agree on which items are the head; one
  helper, not two sorts (principle 5).
- **Integer ceil for the decile**, as in §2 (`-(-n // 10)`), not float ceil.
- **Numbers in prose:** `notes/results.md` quotes numbers; the generated
  block is compared with the code's output (AC12); the paragraph quotes only
  numbers in the block.
- **Ruff `E,F,I,B,UP`**: fix code, no suppressions. No new dependency.
- **`data/` absent in the worktree:** `needs_data` tests skip there; the
  implementer sets `MOVIELENS_DIR` to the main checkout's data (read-only) once.

## Verified against the codebase

Re-read on `main` at `f2bc1e1` (§1, §2 and §3 merged):

- `docs/architecture.md:34-36` — `Modules (layer pure): split, metrics,
  baseline, rerank, model, stats`; `Modules (layer io): data, train,
  coldstart, explore`. `metrics` and `baseline` are already registered as
  pure core: no layer edit is needed. `docs/architecture.md` records the one
  exception, `explore` (io) imports `data` (io).
- `tests/architecture_check.py` — pure → `{config, pure}`; `FORBIDDEN_EXTERNAL`
  includes `os`, `pathlib`: `metrics.py` and `baseline.py` import only pandas,
  NumPy, `math`, `dataclasses`, typing.
- `src/movie_recommender/stats.py:16,41,50-56` — `typing.Protocol` `_Rated`
  and `summarize`, which counts ratings per item with `np.bincount`, ranks
  the top decile with `np.argsort(-per_item, kind="stable")` (ties to the
  lower index) and takes `top_n = -(-n_items // 10)`: the definition
  `top_decile_items` must match.
  `stats.py` is pure; `metrics.py` may import from `stats` (pure → pure) or
  keep its own helper; the plan prefers one shared helper (see Where this
  goes).
- `src/movie_recommender/data.py:21-38` — `Dataset` with `ratings`, `items`,
  `genres` (`(n_items, 19)` `uint8`), `n_users`, `n_items`; `data.py:144`
  `load_dataset`.
- `src/movie_recommender/explore.py:15-18,21,39,46-` — `BEGIN`, `END`,
  `SPLIT_BEGIN`, `SPLIT_END`; `splice_block(text, block, begin=BEGIN,
  end=END)`, `write_block(path, block, begin=BEGIN, end=END)`; `main(argv)`
  with `--write` and `--split` (the `if args.split:` branch builds
  `time_split(dataset.ratings)` and the two `evaluation_set` calls).
- `src/movie_recommender/split.py:16-20,29,65-80,83` — frozen `Split`
  (`train`, `val`, `test`), `time_split(ratings, train_frac=0.8,
  val_frac=0.1)`, `RELEVANT_MIN_RATING = 4`, frozen `EvalSet` (`relevant`
  frame with `user_idx`, `item_idx`; `users` array; `n_ratings`,
  `n_users_in_period`, `n_items_in_period`, `n_users_cold`, `n_items_cold`,
  `n_ratings_cold`, `n_relevant_raw`, `n_relevant_dropped`,
  `n_users_without_relevant`) and `evaluation_set(period, train)`.
- `tests/fixtures.py` — `RATINGS` (5 rows), `ITEMS` (4 items, item 40 unrated),
  `flags`, `write_movielens(folder, ratings, items, genres)`;
  `tests/test_explore.py` — the `block` and `split_block` fixtures (the latter
  uses 20 ratings, because three non-empty periods need more than 5 rows) and
  the marker cases; `tests/test_split.py`, `tests/test_split_real.py` and
  `tests/test_data_real.py` — the `needs_data` patterns.
- `pandas` 3.x, `numpy` 2.x per `uv.lock`. No new dependency.

## Where this goes

- **Modules touched:** `src/movie_recommender/explore.py` (the `--baseline`
  mode, mutually exclusive with `--split`, its marker pair, and a small
  helper for the shared split and evaluation-set wiring);
  `src/movie_recommender/stats.py` only if the decile helper is shared (see
  below).
- **New modules:**
  - `src/movie_recommender/metrics.py` — pure core: per-list metrics, the
    aggregate `evaluate`, `Metrics`, `relevant_by_user`, `top_decile_items`
    and the Markdown block.
  - `src/movie_recommender/baseline.py` — pure core: the popularity ranking and
    the popularity recommender.
  - `tests/test_metrics.py`, `tests/test_baseline.py`,
    `tests/test_baseline_real.py` (`needs_data`); `tests/test_explore.py`
    gains the `--baseline` cases.
  - `notes/results.md`.
- **Why there:** the metrics and the recommender are logic over arrays and
  frames with no I/O, so they belong in the pure core (principles 1, 3, 9) and
  both names are already in that layer's list. Reading data, splitting and
  writing the note stay in `explore.py` (I/O layer, the one recorded
  exception to `data`); a separate entry module would need a second
  exception, which is the owner's call (spec I7). `popularity_ranking` is the
  single place that sorts items by train count with the lower-index tie rule;
  `top_decile_items` takes its first `ceil(0.10 × n)` items from it (principle
  5), and `stats.summarize`'s decile (§2) agrees by test, not by sharing code
  (one number, two modules; if the implementer finds a clean shared helper in
  `stats.py` it may use it, with the divergence recorded in Progress).
- **Budget lines:** None.

## Subtasks

Each ends with `npm run verify` green and a commit `§4: <what>`.

1. **Per-list metrics** (B1–B4): tests first (`test_metrics.py`: AC1–AC4),
   then `recall_at_k`, `ndcg_at_k`, `intra_list_diversity`, `popularity_share`,
   with the I1, I2, I5 code comments.
2. **Aggregates** (B5–B7): tests first (AC5, AC6), then `Metrics`, `evaluate`,
   `relevant_by_user`, `top_decile_items`, with the I3, I4 code comments.
3. **Baseline** (B8, B9): tests first (`test_baseline.py`: AC7, AC8), then
   `popularity_ranking` and `recommend_popular`, with the I6 code comment.
4. **Results block** (B10): test first (AC9, exact string), then
   `render_results_markdown`.
5. **`explore --baseline`** (B11): tests first (`test_explore.py`: AC10; use
   a 20-rating fixture like `split_block`'s, plus a test that `--split
   --baseline` together is rejected), then the mode, built on the
   parameterised marker writer and `tests/fixtures.py`, with the shared
   split/evaluation-set helper; update the README command block.
6. **Real data and notes** (B12, AC11, AC12): `tests/test_baseline_real.py`
   (`needs_data`), run once with `MOVIELENS_DIR` set to the main checkout's
   data; generate `notes/results.md` with `explore --baseline --write`; add
   the interpretation paragraph quoting only numbers in the block; AC13 via the
   architecture test.

## Tests

| Behaviour | Test that fails if the line is mutated |
| --- | --- |
| B1 denominator and truncation | AC1: `|relevant|` not `k`; a hit just beyond `k` is not counted; empty relevant raises |
| B2 discount and IDCG | AC2: `1/log2(r+1)` with 1-based rank (a 0-based rank changes the value); IDCG with `min(k,|rel|)`; hits at ranks 1 and 3; perfect = 1.0; none = 0.0 |
| B3 Jaccard | AC3: identical 0, disjoint 1, partial overlap hand fraction, mean over pairs of a 3-list, empty-union pair 0, one item 0.0, only the first `k` items used |
| B4 share | AC4: 0.25 case, first `k` only, empty list 0.0 |
| B5 each metric and means | AC5: five distinct hand values, one assertion each; missing user raises; empty set raises; coverage over the union and `n_items` denominator (unrated item in the fixture) |
| B6 mapping | AC6: plain ints, grouped by user |
| B7 decile | AC6: n = 10 → 1 item, n = 11 → 2 items, tie by lower index, only `train` rows counted |
| B8 ranking | AC7: count desc, tie lower index, unrated last in index order, every item once |
| B9 masking | AC8: train items skipped; validation-only item kept; fewer than `k` unseen → all unseen; cold user sees nothing; exactly `k` when enough |
| B10 text | AC9: exact string compare |
| B11 | AC10: create, replace-only-block, text outside kept; `--baseline` never touches data or split markers |
| B8–B11 on real data | AC11: user count equals §3's, metrics in `[0,1]`, no seen item recommended, decile size 169 |
| B12 | AC12: block equals generated output |
| layering | AC13: `test_architecture` over the real tree |

Network and model calls: none.

## Validation

- `npm run verify` green.
- `npm run check:intent` PASS.
- With `MOVIELENS_DIR` set to the real data: `uv run pytest -q` passes with
  the `needs_data` tests running.
- Live check: `explore.py` gains a mode and has a `main()` (`REVIEW-POLICY.md`
  live checks, rule 1). Owner steps, from the main checkout after merge:
  `uv run python -m movie_recommender.explore --baseline` and compare the
  block with `notes/results.md`; you should see one row, "popularity", with
  Recall@10, NDCG@10, Coverage, Diversity and Popularity, and the number of
  evaluated and dropped users.

## Assumptions I made

- `Metrics` is a frozen dataclass; recommendation lists are Python lists or
  NumPy integer arrays; the recommendation set is a `dict[int, list[int]]`.
- `recommend_popular` may loop per user (943 users): vectorising is not
  required.
- The Markdown number format is fractions with 4 decimals (spec B10), the
  user counts with thousands separators as in §2.
- The interpretation paragraph in `notes/results.md` is hand-written by the
  implementer from the generated numbers and reviewed by the owner.
- If §3's marker writer or `EvalSet` fields differ from its spec at merge, the
  coordinator revises this plan before the implementer starts.

## Progress

<!-- The implementer appends here, one entry per phase: date, commits, what
shipped, test counts, anything that diverged from the plan. Nothing above
this line is the implementer's to edit. -->

### 2026-11-27 — implementation (all six subtasks)

- Commits: per-list metrics (+ NDCG hand-value fix), popularity baseline,
  aggregates and results Markdown, `explore --baseline`, real-data tests and
  `notes/results.md` (hashes in `git log feat/4-metrics-popularity-baseline`).
- Shipped: `metrics.py`, `baseline.py`, `explore --baseline` (mutually
  exclusive with `--split`; shared `split_and_val` helper plus
  `baseline_block`), README line, `notes/results.md` with the generated block
  and a paragraph quoting only block numbers.
- Tests: 181 passed with `MOVIELENS_DIR` set (needs_data tests ran); without
  data the 11 needs_data tests skip.
- Divergences: subtask 3 (baseline) was committed before subtask 2
  (aggregates) because `top_decile_items` reuses `popularity_ranking`, so
  `metrics` imports `baseline` (pure to pure). `stats.summarize` is not
  changed: its decile agrees by definition (stable argsort, integer ceil);
  AC11 pins 169 items. `K = 10` is a constant in `explore.py`.

### 2026-11-27 — round 1 rework (review.md findings)

- Commit: `§4: rework r1: pin baseline_block wiring, tie order, decile agreement` (see `git log`).
- `test_explore.py` baseline fixture is now 30 items, 20 users, unequal
  counts, mixed genres, an item that is most rated overall but not in train;
  `test_baseline.py` gains a 20-item tie-order test; `test_stats.py` pins
  `summarize.top_decile_share` against `top_decile_items`; the render test
  uses an `EvalSet.users` length different from `n_users`; one-line comment on
  `popularity_share`.
- Tests without data: 172 passed, 11 skipped. Mutants E3, E4, E6, E10, E11
  (fail in `test_baseline_prints_baseline_block` and the write tests), B3
  (`test_ranking_tie_order_with_many_items`) and M31
  (`test_render_results_markdown_exact`) each now fail without MOVIELENS_DIR.

### 2026-11-27 — round 2 rework (review.md findings)

- Commit: `§4: rework r2: catalogue of 31 items in the baseline fixture` (see `git log`).
- The `baseline_block` fixture has 31 items (30 and 31 unrated), so the
  whole-catalogue decile (4 items) differs from 30 or fewer (3). Two comments
  in `test_baseline.py` corrected (12 unrated items; quicksort does not keep
  ties in index order). No source change.
- Tests without data: 172 passed, 11 skipped. Mutants X7, X8, X5, and again
  E3, E4, E6, E10, E11, each fail in `test_baseline_prints_baseline_block`
  (and the write tests) without MOVIELENS_DIR.

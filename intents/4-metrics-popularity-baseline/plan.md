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

- **Built on an unmerged base.** §3 (`blocked_by`) is being implemented now:
  this plan relies on `Split`, `EvalSet` (`relevant`, `users`, the cold
  counts) from §3's spec B1, B7, B8 and on §3's parameterised marker writer in
  `explore.py` (§3 plan, subtask 4). **Re-read every item below on `main`
  after §3 merges, before the implementer starts, and revise this plan if
  any moved.**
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

Re-read on `main` at `77cfcdf` (§3 **not merged**; §3 items are cited from
its spec and plan and must be re-read as code after the merge):

- `docs/architecture.md:34-36` — `Modules (layer pure): split, metrics,
  baseline, rerank, model, stats`; `Modules (layer io): data, train,
  coldstart, explore`. `metrics` and `baseline` are already registered as
  pure core: no layer edit is needed. `docs/architecture.md` records the one
  exception, `explore` (io) imports `data` (io).
- `tests/architecture_check.py` — pure → `{config, pure}`; `FORBIDDEN_EXTERNAL`
  includes `os`, `pathlib`: `metrics.py` and `baseline.py` import only pandas,
  NumPy, `math`, `dataclasses`, typing.
- `src/movie_recommender/stats.py:16,41` — `typing.Protocol` `_Rated` and
  `summarize`, which ranks the top decile by rating count with `kind="stable"`
  ties to the lower index and integer ceil `-(-n_items // 10)`
  (`stats.py:54-56`): the definition `top_decile_items` must match.
  `stats.py` is pure; `metrics.py` may import from `stats` (pure → pure) or
  keep its own helper; the plan prefers one shared helper (see Where this
  goes).
- `src/movie_recommender/data.py:21-38` — `Dataset` with `ratings`, `items`,
  `genres` (`(n_items, 19)` `uint8`), `n_users`, `n_items`; `data.py:144`
  `load_dataset`.
- `src/movie_recommender/explore.py:13-14,17-39,42-` — `BEGIN`, `END`,
  `splice_block`, `write_block`, `main(argv)` with `--write`; §3 parameterises
  the markers and adds `--split`.
- `tests/fixtures.py:32,36` — `flags`, `write_movielens(folder, ratings, items,
  genres)`; `tests/test_explore.py:9-60` — the `block` fixture and marker
  cases; `tests/test_data_real.py` — the `needs_data` pattern.
- `intents/3-time-split/spec.md` B1, B7, B8, B10 and `plan.md` subtask 4 —
  `Split` (`train`, `val`, `test`), `EvalSet` (`relevant` frame,
  `users` array, the nine counts, among them `n_users_cold`), and
  `explore --split` with parameterised markers — **to re-read as code after
  §3 merges**.
- `pandas` 3.x, `numpy` 2.x per `uv.lock`. No new dependency.

## Where this goes

- **Modules touched:** `src/movie_recommender/explore.py` (the `--baseline`
  mode on top of §3's parameterised markers); `src/movie_recommender/stats.py`
  only if the decile helper is shared (see below).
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
5. **`explore --baseline`** (B11): tests first (`test_explore.py`: AC10), then
   the mode, built on §3's parameterised marker writer and
   `tests/fixtures.py`; update the README command block.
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

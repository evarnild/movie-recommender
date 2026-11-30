<!-- generated-by: movie-recommender/build-plan@0.3.0 -->
# §10 plan — Add MRR (mean reciprocal rank) to the evaluation harness

Intent: [intent.md](intent.md) · Spec: [spec.md](spec.md)

Approved before any code exists. If the plan turns out wrong mid-execution,
stop, fix the plan, and re-approve — don't push through.

## Goal

Add `mrr_at_k` and a `Metrics.mrr` field after `ndcg`, an `MRR@{k}` column right
after `NDCG@{k}` in the three tables (`baseline`, `rank`, `mmr`), regenerate the
committed blocks with every old cell unchanged byte for byte, and add a short,
numbers-from-the-block passage to `notes/results.md` that compares how MRR orders
popularity, MF (MSE) and MF (BPR) with Recall and NDCG and states this project's
definition against ZDF's published one.

## Risks

- **Re-read on `main` at `2a66841` (§1–§7 merged; §8 in review on its own branch).**
  The spec was written when §7 was unmerged and says "if §7's review changes any of the
  three renderers the spec needs a revision". §7 is merged and the code was re-read
  below: `render_mmr_markdown` exists as the spec described it (rows
  `(similarity, lambda, Metrics)`, `lambda` in ASCII), so no revision is needed.
- **Positional `Metrics(...)` constructors.** `Metrics` is a frozen dataclass built
  positionally in tests (`tests/test_metrics.py` lines 306-308, 344-348, 375-376, 385;
  `tests/test_plots.py:13`). Inserting `mrr` after `ndcg` shifts every later field: a
  test that is not updated would pass the wrong number into the wrong field and could
  still pass. Each call is updated with an explicit, distinct `mrr` value, and the
  new tests pass `Metrics` by keyword so a swapped field changes an outcome.
- **A mean that cannot tell the aggregation apart.** `mrr` over users with equal
  first-hit ranks would pass with max, last or mean. The AC2 fixture needs users with
  different first-hit ranks, one with no hit, and `|relevant|` different, so the mean,
  the max, the last user and "sum / n_relevant" all differ.
- **First hit exactly at rank `k` and `k + 1`.** The off-by-one on the cut-off
  (`recommended[:k]` against `[:k + 1]`) is the classic slip; AC1 pins both sides.
- **Copying a number into the notes.** The B5 passage must quote only numbers from the
  regenerated blocks; the implementer reads them from the generated block, never from
  memory, and the reviewer checks each (pass 6).
- **Regeneration touches the PNG.** `explore --mmr --write notes/results.md` also
  rewrites `notes/accuracy_vs_diversity.png`. MRR does not change the figure, so the
  regeneration uses `--figure <a temp path>` and the committed PNG stays untouched
  (`git status --short` must show only `notes/results.md` and the code and test files).
- **Stale prose next to a new column.** `notes/results.md` says "the five metrics" in
  the section after the `rank` block. That sentence stays true of the five it lists, and
  the spec limits the notes change to B5, so it is not edited; the B5 passage follows it
  and covers MRR. (If the reviewer wants the count reworded, that is a spec change.)
- **Parallel work.** §8 (in review) also edits `README.md` and `notes/results.md` (its
  own block and section); the two meet only in those files and the second to merge is
  rebased by the coordinator. No code file overlaps (`metrics.py` is not edited by §8).

## Verified against the codebase

Re-read on `main` at `2a66841`:

- `src/movie_recommender/metrics.py:19-26` — `recall_at_k(recommended, relevant, k)`:
  empty `relevant` raises `ValueError("relevant must not be empty")`; first `k` entries
  count; a shorter list is scored as it is. `mrr_at_k` goes beside it with the same
  guard and message. **`recall_at_k` and `ndcg_at_k` do not validate `k`** (no `k < 1`
  check exists; `k = 0` makes `recall_at_k` return 0.0 and `ndcg_at_k` divide by an
  empty ideal, `ZeroDivisionError`). Spec B1 says `mrr_at_k` raises `ValueError` for
  `k < 1` "with the same messages" as `recall_at_k`, which has none. The implementer
  adds a guard to `mrr_at_k` only, with its own message `"k must be at least 1"` (the
  wording §7/§8 already use), tests it with `match=`, and does **not** touch
  `recall_at_k` or `ndcg_at_k` (out of scope; noted in Assumptions).
- `src/movie_recommender/metrics.py:29-37` — `ndcg_at_k`, the rank-sensitive sibling
  whose neighbour `mrr_at_k` is.
- `src/movie_recommender/metrics.py:66-73` — `@dataclass(frozen=True) class Metrics`:
  `recall, ndcg, coverage, diversity, popularity, n_users`. `mrr: float` goes after `ndcg`.
- `src/movie_recommender/metrics.py:95-135` — `evaluate(recommendations,
  relevant_by_user, genres, popular, n_items, k)`: `mean(score)` helper over the users of
  `recommendations`, one `mean(lambda u, rec: ...)` per metric; add `mrr=mean(lambda u,
  rec: mrr_at_k(rec, relevant_by_user[u], k))` after `ndcg`.
- `src/movie_recommender/metrics.py:131-142` — `render_results_markdown(metrics, k,
  eval_set)`: header, separator, one row `popularity` with `Users evaluated` and `Users
  dropped (not in train)`; `render_ranking_markdown(rows, k, eval_set)` (144-160)
  and `render_mmr_markdown(rows, k, eval_set)` (163-205, §7: one table per
  similarity, the `lambda = 1.0` base for the recall change column). Each header and
  separator gets one more column after NDCG; the `mmr` renderer's last column
  ("Recall change vs lambda = 1.0 (points)") is unchanged.
- `src/movie_recommender/explore.py:101,148,184` — the three `evaluate(...)` call sites
  (`baseline_block`, `rank_block`, `mmr_rows`) pass `Metrics` through; none lists the
  fields, so `explore.py` needs no change (expected: none).
- `src/movie_recommender/plots.py` — reads `m.recall`, `m.diversity`, `m.coverage` only
  (`tests/test_plots.py:13` builds `Metrics(recall, 0.5, coverage, diversity, 0.5, 69)`
  positionally, to be updated).
- `tests/test_metrics.py:150-175` — the AC5 fixture of §4 (`RECS`, `RELEVANT`, `POPULAR`,
  `GENRES2`), with hand values recall 0.5, NDCG 0.444949, coverage 0.6, diversity 7/9,
  popularity 7/18: its first-hit ranks are user 0: item 0 at rank 1 (relevant {0,2,5,6});
  user 1: recommended [3, 4], relevant {4} → rank 2; user 2: recommended [5, 0, 1] with
  relevant {7, 8} → no hit. So MRR on it is (1 + 0.5 + 0) / 3 = 0.5 — **equal to
  recall (0.5)**, so this fixture alone cannot prove the field; AC2 therefore uses a
  second fixture (below) in which `mrr` differs from all of the other five.
- `tests/test_metrics.py:276-320` — the exact-string renderer tests and
  `tests/test_metrics.py:340-385` — the `mmr` renderer tests (`k = 10` and `k = 5`).
- `tests/test_rank_real.py`, `tests/test_baseline_real.py`, `tests/test_mmr_real.py` —
  the `needs_data` tests that compare the committed blocks with real output.
- `notes/results.md` — the `baseline` block (a row with `Users dropped` column), the
  `rank` block (`| popularity | 0.0961 | 0.1117 | 0.0434 | 0.8271 | 1.0000 | 69 |`,
  MF (MSE) `0.0467 | 0.0584 | 0.0999 | 0.7988 | 0.5884`, MF (BPR) `0.0874 | 0.1187 |
  0.1243 | 0.7934 | 0.8391`, "Users dropped (not in train): 116") and the `mmr` block;
  the section "What the ranking comparison says" with its "five metrics" sentence.
- `README.md` — the command block for `explore` modes; no change expected (the commands
  and their flags do not change).
- `docs/architecture.md`, `tests/architecture_check.py` — `metrics` is pure core; no new
  import is needed (`mrr_at_k` uses nothing new).
- `scripts/size-baseline.json` — `metrics.py` is about 205 lines, under the budget.

## Where this goes

- **Modules touched:** `src/movie_recommender/metrics.py` (function, field, `evaluate`,
  three renderers); `tests/test_metrics.py`, `tests/test_plots.py` (positional
  `Metrics(...)` constructors), `tests/test_explore.py` and `tests/test_explore_mmr.py`
  (wiring), `tests/test_baseline_real.py`, `tests/test_rank_real.py`,
  `tests/test_mmr_real.py` (real blocks); `notes/results.md` (regenerated blocks and the
  B5 passage).
- **New modules:** none.
- **Why there:** rank metrics and their tables live in `metrics.py` (pure core,
  principles 1 and 3); `explore` only wires. Nothing new is imported, so no layer change.
- **Budget lines:** None.

## Subtasks

1. **`mrr_at_k`** (B1, AC1): tests first in `tests/test_metrics.py`, then the function
   beside `ndcg_at_k`, with the comments for I1 (first `k`, a hit beyond `k` scores 0)
   and I2 (no hit scores 0.0); guards for empty `relevant` (same message as
   `recall_at_k`) and `k < 1` (`"k must be at least 1"`), each tested with `match=`.
2. **`Metrics.mrr` and `evaluate`** (B2, AC2): add the field after `ndcg`; update every
   positional `Metrics(...)` in `tests/test_metrics.py` and `tests/test_plots.py` with
   distinct `mrr` values; add the AC2 test (a new fixture, below) and keep the existing
   five-value assertions unchanged; comment I3 at `evaluate`.
3. **The three renderers** (B3, AC3): tests first (exact strings for `k = 10` and
   `k = 5`, and an MRR value that appears in the right column and nowhere else), then
   the `MRR@{k}` column after `NDCG@{k}` in `render_results_markdown`,
   `render_ranking_markdown` and `render_mmr_markdown`. Existing exact-string tests are
   updated for the new column; no assertion on an old column is loosened.
4. **`explore` wiring** (AC4): extend the no-data explore tests so that each of
   `--baseline`, `--rank` and `--mmr` prints the new column with the value `evaluate`
   computed; expected blocks come from independently computed numbers (a hand-built
   `Metrics` or numpy), not from the renderer under test.
5. **Real run** (B4, B5, AC5, AC6): regenerate the three blocks with
   `explore --baseline --write notes/results.md`, `explore --rank --write notes/results.md`
   and `explore --mmr --write notes/results.md --figure <temp path>` (each, with
   `MOVIELENS_DIR` pointing at the main checkout's data, read-only); check with a diff
   that every old cell is unchanged; run each command twice for byte identity; add the
   B5 passage after the `rank` block's "What the ranking comparison says" section,
   quoting only numbers present in the regenerated blocks; extend the three real-data
   tests (pinned literals for the old five metrics and 69 / 116 as in AC5, and
   `0 <= MRR@10 <= 1`).
6. **Architecture and size check** (AC7): run `tests/test_architecture.py`
   unchanged; confirm no import was added to `metrics.py`.

## Tests

- **AC1** (`tests/test_metrics.py`, each case its own assert):
  - first hit at rank 1 → `1.0`, rank 2 → `0.5`, rank 3 → `1/3` (`pytest.approx`);
  - no hit in the first `k` → `0.0`;
  - hit only at rank `k + 1` → `0.0`, and the same list with `k + 1` scores
    `1 / (k + 1)` (kills `[:k]` → `[:k + 1]` and `[:k - 1]`);
  - hit exactly at rank `k` → `1 / k` (kills an off-by-one in the other direction);
  - a later second hit changes nothing (kills "sum of reciprocals");
  - a list shorter than `k` with a hit, and one without;
  - `relevant` empty → `ValueError` with `match="relevant must not be empty"`;
  - `k = 0` → `ValueError` with `match="k must be at least 1"` (where, without the
    guard, numpy or division would raise first: the `match=` is what makes it a test of
    the guard).
- **AC2** (`tests/test_metrics.py`): a new fixture of four users, `k = 3`, hand values
  written in a comment and **recomputed by the implementer**: first-hit ranks 1, 3, none
  and 2, so `mrr = (1 + 1/3 + 0 + 1/2) / 4 = 11/24 ≈ 0.458333`, with `|relevant|`
  different per user so that it differs from recall, NDCG, coverage, diversity and
  popularity on the same fixture (each of the six asserted on its own line, and each
  compared with a distinct hand value). Kills: mean → max / last / sum, a wrong `k`,
  `relevant_by_user[u]` swapped for another user's set, and the field placed in the
  wrong position (constructed by keyword). The §4 AC5 fixture's five values stay
  asserted unchanged (its MRR, 0.5, equals recall there, so it is not used to prove
  `mrr`).
- **AC3** (`tests/test_metrics.py`): exact-string tests for the three renderers with the
  column, for `k = 10` and `k = 5` (`MRR@5` right after `NDCG@5`); a value distinct per
  column so that a column in the wrong place fails; the `mmr` recall-change column
  unchanged. Kills: the header literal `10`, the column after the wrong one, `.4f` →
  `.3f`, and swapping `ndcg` and `mrr` in the row.
- **AC4** (`tests/test_explore.py`, `tests/test_explore_mmr.py`): the three modes on the
  existing fixtures, with the expected `MRR@10` computed by hand (or numpy) from the
  fixture's recommendations and relevant sets. Kills a field dropped from a row.
- **AC5** (`needs_data`): as the spec lists; the old-value literals are asserted, so a
  retrained model that moves a number fails.
- **AC6** (review pass 6): every number in the B5 passage is in the blocks; if §9 has
  landed its provenance test also covers it.
- **AC7:** `tests/test_architecture.py` unchanged and green.
- **Mutants the implementer runs** (each restored by copy): `[:k]` → `[:k + 1]` and
  `[:k - 1]`; `1 / rank` → `1 / (rank + 1)` and `1 / (rank - 1)` (rank 1 → division by
  0 is a different failure, so the intended mutant is `rank` 0-based); sum instead of
  first hit; `mean` → `max` in `evaluate`; `mrr=` using `ndcg_at_k`; the column after
  `Coverage`; the literal `10` in a header; `.4f` → `.3f` in one renderer; `if False`
  for each of the two guards in `mrr_at_k`.

## Validation

- `npm run verify` green (no data), and the same with `MOVIELENS_DIR` set once.
- `npm run check:intent` PASS (or ROUTE with a reason in `review.md`).
- **Live check:** probably none. `REVIEW-POLICY.md` → "Live checks" names `train`,
  `coldstart`, any `main()` entry point and a new runtime path; this change adds
  none (`explore.py` is untouched; `main()` is exercised but not edited). The reviewer
  decides; if it says owed, the steps are `explore --baseline`, `--rank` and `--mmr`
  (with `--figure <temp>`) compared with the committed blocks, which the regeneration
  in subtask 5 already did.
- Review tier: Attested (`src/**`, `tests/**`, `notes/**`).

## Assumptions I made

- **`k < 1` guard (spec B1) differs from the code.** The spec says `mrr_at_k` validates
  `k` "exactly as `recall_at_k` does" with "the same messages"; the code shows
  `recall_at_k` has no `k` check. The plan resolves it by adding a `k < 1` guard to
  `mrr_at_k` only (message "k must be at least 1"), because the spec explicitly wants
  `k < 1` to raise. Adding the same guard to `recall_at_k` and `ndcg_at_k` would be
  scope creep (it would change §4's behaviour) and is not done. If the owner prefers no
  `k` guard on `mrr_at_k` (to match its siblings exactly), say so before the build.
- The §4 AC5 fixture cannot prove `mrr` (it equals recall there), so AC2 uses its own
  fixture; the spec says "on a fixture of users with different lists..." and does not
  name the §4 one for `mrr`, only for the five unchanged values.
- The B5 passage is the only prose change; the "five metrics" sentence stays.
- `--figure` points at a temp path during regeneration, so the committed PNG is not
  rewritten (MRR does not affect the figure).
- The §8 branch will conflict with this one only in `README.md` and `notes/results.md`;
  the coordinator rebases whichever merges second.

## Progress

<!-- The implementer appends here, one entry per phase: date, commits, what
shipped, test counts, anything that diverged from the plan. Nothing above
this line is the implementer's to edit. -->

### Phase 1 (subtasks 1-6), 2026-11-30

- Commits: 452b967 (mrr_at_k, `Metrics.mrr`, `MRR@{k}` column in the three renderers, with
  their tests), 13b97eb (explore wiring tests), e7d84a0 (regenerated blocks, B5 passage,
  real-data tests); the Progress entry and `status: in-review` follow in the last commit.
- Shipped: `mrr_at_k` with its own `k < 1` guard ("k must be at least 1", per the owner
  decision; `recall_at_k` and `ndcg_at_k` untouched), `Metrics.mrr` after `ndcg`, the
  `MRR@{k}` column after `NDCG@{k}` in `baseline`, `rank` and `mmr`; the new four-user
  fixture (MRR 11/24, distinct from the other five); every positional `Metrics(...)` in
  tests replaced by explicit values or keywords; explore tests that compare the printed
  MRR cell with a plain-loop MRR computed apart from `mrr_at_k` (no renderer);
  three blocks regenerated with `MOVIELENS_DIR` on the main checkout's data and `--figure`
  on a temp path (the committed PNG is untouched); every old cell unchanged (checked
  by removing the MRR column from the new lines and comparing with the old file), a second
  run of the three commands gave a byte-identical `notes/results.md` and an identical PNG;
  the B5 passage (an `###` subsection closing "What the ranking comparison says");
  real-data tests pin the old cells (0.0961 / 0.1117 / 0.0434 / 0.8271 / 1.0000 and so on,
  69 users, 116 dropped) and `0 <= MRR@10 <= 1`.
- MRR@10 found (69 users): MF (BPR) 0.2280, popularity 0.1721, MF (MSE) 0.1055; same order
  as NDCG@10, differs from Recall@10 only in the top two places.
- Tests (measured): `npm run verify` without data 349 passed, 27 skipped; with
  `MOVIELENS_DIR` set, `uv run pytest` 376 passed.
- Mutants run (each restored by copy): all 24 killed by the no-data tests (`[:k]` to
  `[:k + 1]` and `[:k - 1]`; `1 / (index + 2)`; `1 / (index + 0.5)`; sum of reciprocals;
  mean to max; mean to last user; `ndcg_at_k` in place of `mrr_at_k`; `k + 1` in
  `evaluate`; another user's relevant set; `if False` for each guard; the literal `10` in
  each of the three headers; `.3f` in each renderer; ndcg and mrr swapped in each renderer;
  the column after Coverage in each renderer).
- Divergences: none from the plan. The "distinct from the other five" assertion uses a
  0.005 margin (NDCG on the new fixture is 0.4490 against MRR 0.4583).

### Rework, review round 1, 2026-11-30

- README.md line 23 (`--rank` comment): "five ranking metrics" changed to "six ranking metrics"
  (one word; nothing else in README.md). Verify without data: 349 passed, 27 skipped.


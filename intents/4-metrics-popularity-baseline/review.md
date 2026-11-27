<!-- generated-by: movie-recommender/review@0.3.0 -->
# §4 review — Step 3: evaluation metrics and popularity baseline

verdict: rework
tier: reviewed
reviewed-commit: 254de6d0b8f7381db98ab9c118d99962b2b31441
round: 1
sampled: no
run: auto
live-check: owed

The paths alone (`src/movie_recommender/{metrics,baseline,explore}.py`,
`tests/**`, `notes/`, `README.md`) would make this **attested**; `review_tier:`
is empty. Input 3 raises it to **reviewed** because of the HIGH finding, so
after the rework the owner reads the diff. `npm run sdlc:scan -- --sample-due
auto --exclude 4`: `sampled: no`. `konmari: skip` is the owner's choice, not a
finding.

## Passes
| # | Pass | Result |
| --- | --- | --- |
| 1 | Intent and plan match | findings (1) (the decile agreement the plan promised, see Findings) |
| 2 | Type check | pass |
| 3 | Behaviour against the spec | pass. Formulas and hand values are right, and the real-data numbers reproduce from scratch. |
| 4 | Tests prove the behaviour | findings (4) |
| 5 | Conventions | pass |
| 6 | Numbers in prose | pass |
| 7 | Documentation | pass |
| 8 | Guardrails and hygiene | pass |
| 9 | Repository-specific footguns | pass (the list is empty) |
| 10 | Architecture | findings (1) |

## Type check
```
> movie-recommender@0.0.0 check:intent
> node scripts/check-intent.mjs

type-check: PASS (intent 4, feature)
  note:  9 file(s), 761 line(s) changed outside intents/.
```
exit 0

## Findings
- **HIGH** `src/movie_recommender/explore.py:78`: no test proves that the "popular" set is computed from train only (spec B7, I4, B11). Mutant E4 (`top_decile_items(split.train, …)` → `top_decile_items(dataset.ratings, …)`, so validation and test rows feed the evaluation) survives both with and without `MOVIELENS_DIR`. In the `test_explore.py` fixture every item gets equal counts, so the decile is the same whichever frame is used, and on the real data Popularity stays 1.0000 either way. **Needs rework:** give the `baseline_block` fixture in `tests/test_explore.py` (or a new `baseline_block` test) ratings whose most-rated item in train differs from the most-rated item over all periods, and enough items that the Popularity cell changes. Then confirm E4 dies without data.
- **MEDIUM** `src/movie_recommender/explore.py:73,77,78,80` and `tests/test_explore.py:155-175`: the rest of the `baseline_block` wiring is proven only by `test_baseline_real.py::test_notes_block_equals_generated_output` (needs_data), which skips in every fresh worktree, so `npm run verify` there passes with these mutants in place: E3 (the `K` passed to `recommend_popular` → 5), E6 (the `k` passed to `evaluate` → 5), E10 (the decile computed on `split.val`), E11 (`dataset.genres * 0`). The cause is the 4-item, equal-count fixture: with K = 10 every user's list holds the whole catalogue whatever the cut-off. **Needs rework:** use the same richer fixture as the HIGH finding (more than K + 1 items, unequal counts, mixed genres), so that E3, E6, E10 and E11 also die without data.
- **MEDIUM** `src/movie_recommender/baseline.py:14` (the reviewer cited `:153`) and `tests/test_baseline.py:19`: the AC7 tie rule (ties go to the lower index) is proven only by the needs_data snapshot. Mutant B3 (`kind="stable"` → `kind="quicksort"`) survives the no-data suite. NumPy's quicksort is stable on arrays of 16 or fewer elements, and the fixture has 6 items; with 17 or more items and ties quicksort's order differs from stable. **Needs rework:** add a `popularity_ranking` test with at least 17 items and tied counts (for example 20 items with every third rated once), asserting the exact order.
- **MEDIUM** `intents/4-metrics-popularity-baseline/plan.md` ("Where this goes") and `src/movie_recommender/stats.py:53-54` (principle 5, pass 1): the approved plan accepts that `stats.summarize` keeps its own `argsort(-per_item, kind="stable")[: -(-n//10)]`, on the condition that its decile "agrees by test, not by sharing code". No such test exists. Progress says "agrees by definition; AC11 pins 169 items", but 169 only pins the ceil, not which items. **Needs rework:** add a test that on a fixture with distinct counts and at least 11 items, `summarize(ds).top_decile_share` equals the share of ratings held by `top_decile_items(ds.ratings, n)`.
- **LOW** `tests/test_metrics.py:264-282`: mutant M31 (`metrics.n_users` → `len(eval_set.users)` in `metrics.py:137`) survives, because the fixture uses 1,234 for both. The two are equal on real data today. **Needs rework:** give `EvalSet.users` a length different from `Metrics.n_users` in `test_render_results_markdown_exact`.
- **LOW** `src/movie_recommender/metrics.py:57-61`: `popularity_share` divides a short list by its own length, not by `k`. Its test (`test_share_short_list_divides_by_its_length`) shows this is deliberate, and it is a reasonable reading of "scored as it is (no padding)", but it has no code comment (principle 11). No difference on real data, where every list has 10 items. Worth a look.
- Nit, no action: `notes/results.md`'s header line says "the text outside the markers is mine", but the implementer wrote that text; the owner may want to reword it.

Not findings: `recommend_popular` raising `ValueError` for `k < 1` is unplanned but small, enforces the spec's "k is a positive integer", is tested, and is acceptable scope. Mutants M19 and M20 (`int(user)` and `int(item)` removed in `relevant_by_user`) survive but are equivalent: pandas already yields Python ints there.

### Mutation results (pass 4)
50 mutants, each followed by the full pytest suite twice (without data and with `MOVIELENS_DIR`).
- Killed: `metrics.py` M1–M18, M21–M30 (lines 22–137); `baseline.py` B1, B2, B4–B7 (lines 152–173); `explore.py` E1, E2, E5, E7, E8, E9, E12.
- Survived both runs: **E4** `explore.py:78`; **M31** `metrics.py:137`; M19 and M20 `metrics.py:77` (equivalent).
- Survived only without data (killed with data by `test_notes_block_equals_generated_output`): **B3** `baseline.py`; **E3** `explore.py:73`; **E6** `explore.py:80`; **E10** `explore.py:78`; **E11** `explore.py:77`.

Mutants the rework is expected to kill, without `MOVIELENS_DIR`: E4, E3, E6, E10, E11, B3, M31.

## Not checked
- The owner's own run of `explore --baseline` in a terminal (the live check below).
- That `--baseline` never reads test-period rows was checked only by reading the code: `split_and_val` builds `split.test`, and `baseline_block` never uses it. No test pins it (see the HIGH finding).
- `evaluate` with NumPy-array recommendation lists is exercised only on real data (through `recommend_popular`, which returns lists) and in `recall_at_k`'s numpy test. Lists with duplicate items are outside the spec and were not probed.
- Mutants beyond the 50 run: the `explore --split` and default branches are unchanged apart from using the `split_and_val` helper (E2 killed).
- No end-to-end suite exists, so none was run.

## Live check
- owed: rule 1. `src/movie_recommender/explore.py` has a `main()` and gains the `--baseline` mode.
- steps:
  1. In the main checkout after the rework is merged (data in `data/ml-100k`), run `uv run python -m movie_recommender.explore --baseline`.
  2. Compare the printed table with the block between `<!-- baseline:begin -->` and `<!-- baseline:end -->` in `notes/results.md`.
  3. Run `uv run python -m movie_recommender.explore --split --baseline`.
- you should see:
  - Step 1 prints a header row, an alignment row and one row reading `| popularity | 0.0961 | 0.1117 | 0.0434 | 0.8271 | 1.0000 | 69 | 116 |`, identical to the block in `notes/results.md`.
  - Step 3 exits with an argparse error containing "not allowed with".
  - `git status` stays clean, because nothing is written without `--write`.

## Verified myself vs. taken on trust
Verified by the reviewer in the worktree at `254de6d` (no remote; nothing pushed; `main` gained only `intents/` commits since the branch base): `npm run verify` exit 0 (kit tests, ruff, pytest `170 passed, 11 skipped`); `npm run check:intent` PASS; with `MOVIELENS_DIR` at the real data (read-only) `uv run pytest -q` `181 passed`; `explore --baseline` on the real data prints exactly the block in `notes/results.md`.
- **Independent recount.** A pure-Python script (`python -I`, no project code, no pandas or NumPy) redoes everything from `u.data` and `u.item`: the exact-fraction time-split cuts, the cold-user filter, relevance ≥ 4, the stable popularity order with integer-ceil decile, train-only masking, recall/NDCG/Jaccard/share and coverage over 1,682 items. It gave recall 0.0961, NDCG 0.1117, coverage 0.0434, diversity 0.8271, popularity 1.0000, 69 users, 116 cold users and 169 top-decile items: all match the table.
- **Popularity = 1.0000 is plausible, not a bug.** Every scored user still has at least 22 unseen top-decile items (the most any had seen is 147 of 169); the 73 distinct items shown all sit at train-popularity rank 98 or better, inside the 169-item head.
- **Hand values.** Spec example (B2): DCG 1.5, IDCG 1 + 1/log2(3) + 0.5, NDCG 0.7039181 (the corrected literal 0.703918 from `5fe3ec4` is right; the earlier 0.703915 was wrong). Recall: [5, 2, 9] against {2, 9, 7, 8} gives 0.5 at k = 3 and 0.25 at k = 2. Diversity pairs 2/3, 1, 2/3. The AC5 fixture by hand: recall 0.5, NDCG 0.444949, coverage 0.6, diversity 7/9, popularity 7/18 (five distinct values). Spec wording confirmed in code (recall over |relevant|; 1-based rank discount; IDCG over `min(k, |rel|)`; empty-union Jaccard 0; share over the first k; coverage over the union divided by `n_items`; integer-ceil decile with stable order).
- **Layering.** `metrics` imports `baseline` and `split` (pure to pure), which the architecture test passes and the plan anticipated; `top_decile_items` reuses `popularity_ranking`, so there is no duplicated sort within §4.
- **`explore.py`.** `--split` and `--baseline` are a mutually exclusive group (tested: exit 2); `split_and_val` is shared; `K = 10` is a constant; the existing `--split` and default tests are unchanged and green; the baseline-marker tests leave the data and split markers alone.

**Coordinator, re-run** (worktree at `254de6d`, `git status --short` clean after):
- `npm run verify`: kit tests, ruff clean, `170 passed, 11 skipped`: matches the reviewer and the implementer.
- `npm run check:intent`: PASS: matches.
- E4 (`explore.py:78` decile on `dataset.ratings`), E3 (`explore.py:73` `K` → 5), E6 (`explore.py:80` `k` → 5), E10 (`explore.py:78` decile on `split.val`), E11 (`explore.py:77` `dataset.genres * 0`), B3 (`baseline.py:14` `kind="stable"` → `"quicksort"`), M31 (`metrics.py:137` `metrics.n_users` → `len(eval_set.users)`): each survives without `MOVIELENS_DIR` (`170 passed, 11 skipped`): match.

Taken on trust: none of the quoted numbers.

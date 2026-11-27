<!-- generated-by: movie-recommender/review@0.3.0 -->
# §4 review — Step 3: evaluation metrics and popularity baseline

verdict: escalate
tier: reviewed
reviewed-commit: 66e2d1a31d302ce063267fc84b71123a829fa06d
round: 3
sampled: no
run: auto
live-check: owed

The tier stays **reviewed**, and a tier is never lowered. Input 3 raised it in
rounds 1 and 2, through the HIGH finding in each round. This round has no
CRITICAL or HIGH finding. On paths alone it would be attested, and
`review_tier:` is empty. `npm run sdlc:scan -- --sample-due auto --exclude 4`:
`sampled: no`. `konmari: skip` is the owner's choice, not a finding. No finding
needs rework, so the verdict at the Reviewed tier is `escalate`: the owner reads
the diff.

## Passes
| # | Pass | Result |
| --- | --- | --- |
| 1 | Intent and plan match | pass. `git diff ee7efa0..HEAD --stat` shows only `tests/test_explore.py` (6 lines), `tests/test_baseline.py` (5), and in the intent folder `plan.md` (Progress only, +11), `review.md` and `metadata.yml` (`auto_round: 3`). Nothing under `src/`, and no change to `README.md`, `CLAUDE.md`, `notes/`, `pyproject.toml` or `uv.lock`. The rework is exactly what round 2 asked for: a catalogue of 31 items at `tests/test_explore.py:180` and the two corrected comments. |
| 2 | Type check | FAIL. The only error is the owed live check, which is the owner's to clear, not rework. |
| 3 | Behaviour against the spec | pass (unchanged since round 2). No production code changed since `ee7efa0`. With `MOVIELENS_DIR` set, 183 tests pass, including `test_notes_block_equals_generated_output`, so real data still produces the committed block. |
| 4 | Tests prove the behaviour | findings (1, LOW). X7, X8, X5 and the new `n_items - 1` mutant are now killed without data. `n_items + 1` survives and is equivalent on the real data (see Findings). E3, E4, E6, E10, E11, B3 and M31 are still killed. |
| 5 | Conventions | pass (unchanged since round 2). Only test data and comments changed; the fixture is synthetic and nothing in the suite calls a model or an external API. |
| 6 | Numbers in prose | pass. The corrected comments and the new fixture docstring check out. Progress's "172 passed, 11 skipped" and its kill list for X7, X8, X5, E3, E4, E6, E10 and E11 both reproduce. |
| 7 | Documentation | pass (unchanged since round 2) |
| 8 | Guardrails and hygiene | pass. `ruff check` clean; no new dependency, synthetic fixture, no secrets. |
| 9 | Repository-specific footguns | pass (the list is empty) |
| 10 | Architecture | pass (unchanged since round 2). No source change and no `konmari.md`. |

## Type check
```
> movie-recommender@0.0.0 check:intent
> node scripts/check-intent.mjs

type-check: FAIL (intent 4, feature)
  error: A live check is owed and not recorded. Do the steps in intents/4-metrics-popularity-baseline/review.md → ## Live check, then set live_checked: <date> in intents/4-metrics-popularity-baseline/metadata.yml.
  note:  10 file(s), 806 line(s) changed outside intents/.
```
exit 1. The only error is the owed live check, which is the owner's to clear and not a rework finding.

## Findings
- **LOW** `src/movie_recommender/explore.py:78`: mutant **X10** `top_decile_items(split.train, dataset.n_items + 1)` survives the full no-data suite (`172 passed, 11 skipped`). `ceil(32/10)` and `ceil(31/10)` are both 4; the extra index has a train count of 0, so it sorts last and never enters the decile (the measured decile is `[1, 2, 3, 8]` in both cases). On the real data the mutant is equivalent too, since `ceil(1683/10)` and `ceil(1682/10)` are both 169 and the padded index has count 0. One fixture cannot kill both off-by-one directions: `n_items - 1` changes the decile only when `n ≡ 1 (mod 10)`, which the 31-item catalogue meets, and `n_items + 1` only when `n ≡ 0 (mod 10)`. The fixture already kills the more plausible slips (`- 1`, `- 5`, the train count, the overall count). Worth a look; no rework asked.

### Mutation results (pass 4)
Every mutant ran against the full pytest suite without `MOVIELENS_DIR`, through a harness with a byte backup, an assertion that the pattern occurred once and the file changed, and a restore compared with the original; no `git checkout --`.
- **X7** `explore.py:78` `top_decile_items(split.train, split.train["item_idx"].nunique())`: KILLED (3 failed).
- **X8** `explore.py:78` `top_decile_items(split.train, dataset.ratings["item_idx"].nunique())`: KILLED (3 failed).
- **X5** `explore.py:78` `… dataset.n_items - 5`: KILLED (3 failed).
- **X9** `explore.py:78` `… dataset.n_items - 1`: KILLED (3 failed).
- **X10** `explore.py:78` `… dataset.n_items + 1`: **SURVIVED** (`172 passed, 11 skipped`): the LOW above.
- **E3** `explore.py:73` `K` → `5` in `recommend_popular`; **E4** `explore.py:78` `top_decile_items(dataset.ratings, …)`; **E6** `explore.py:80` `K` → `5` in `evaluate`; **E10** `explore.py:78` `top_decile_items(split.val, …)`; **E11** `explore.py:77` `dataset.genres * 0`: each KILLED (3 failed).
- **B3** `baseline.py:14` `kind="quicksort"`: KILLED by `tests/test_baseline.py::test_ranking_tie_order_with_many_items`. **M31** `metrics.py:139` `{len(eval_set.users):,}`: KILLED by `tests/test_metrics.py::test_render_results_markdown_exact`.

Each "3 failed" is the same three tests in `tests/test_explore.py`: `test_baseline_prints_baseline_block`, `test_baseline_write_creates_file_with_baseline_markers` and `test_baseline_write_again_keeps_outside_text_and_other_blocks`. Earlier rounds still stand: no production code changed since `ee7efa0`, so the round-1 and round-2 kills hold (M1–M18, M21–M30, B1, B2, B4–B7, E1, E2, E5, E7–E9, E12, S1–S3, X1–X4, X6); M19 and M20 remain equivalent.

**Surviving mutants (re-run by the coordinator):** X10, `src/movie_recommender/explore.py:78`, `dataset.n_items` → `dataset.n_items + 1` in the `top_decile_items` call. None is asked of a rework.

### Earlier open findings: resolution
- Round 2 HIGH `explore.py:78`, whole-catalogue decile unproven (X7, X8, X5): **resolved**. `tests/test_explore.py:180` builds 31 items (items 30 and 31 unrated); the catalogue decile is 4 items against 3 for any count of 30 or fewer, and X7, X8, X5 each fail without data.
- Round 2 LOW `tests/test_baseline.py:77-79`, wrong comments: **resolved**. "7 rated items and 12 unrated" is correct (8 rated items: item 5 twice, 7 once; the `expected` list holds 12 unrated entries). The quicksort sentence is correct on NumPy 2.5.5: over 300 random arrays of values 0–2, quicksort differs from stable order in 17 at length 4, 113 at length 6 and 300 at length 16; on the test's own 20-item counts, quicksort ≠ stable and stable == `expected`.
- Round 1 findings: all resolved in round 2 (see the history below). E3, E4, E6, E10, E11, B3 and M31 are re-confirmed killed above.
- Round 1 nit (`notes/results.md` header wording): unchanged, still the owner's call.

## Not checked
- The round-1 and round-2 mutants other than those listed were not re-run: production code is unchanged since `ee7efa0`.
- Whether the 20-item tie test also catches B3 on a NumPy build or CPU where quicksort keeps small arrays in index order (measured only on NumPy 2.5.5 here).
- The `baseline_block` fixture builds its expected block with the same library functions: it proves the wiring, not the formulas, which `test_metrics.py` pins with hand values.
- That `--baseline` never reads test-period rows is still checked only by reading the code; leaks through `split.test` are caught only via E4 and X3.
- `explore --baseline` was not run by the reviewer this round; the with-data test `test_notes_block_equals_generated_output` passed instead.
- No end-to-end suite exists, so none was run.

## Live check
- owed: rule 1. `src/movie_recommender/explore.py` has a `main()` and gains the `--baseline` mode.
- steps:
  1. In the main checkout after the merge (data in `data/ml-100k`), run `uv run python -m movie_recommender.explore --baseline`.
  2. Compare the printed table with the block between `<!-- baseline:begin -->` and `<!-- baseline:end -->` in `notes/results.md`.
  3. Run `uv run python -m movie_recommender.explore --split --baseline`.
- you should see:
  - Step 1 prints a header row, an alignment row and the row `| popularity | 0.0961 | 0.1117 | 0.0434 | 0.8271 | 1.0000 | 69 | 116 |`, identical to the block in `notes/results.md`.
  - Step 3 exits with `error: argument --baseline: not allowed with argument --split`.
  - `git status` stays clean, because nothing is written without `--write`.

## Verified myself vs. taken on trust
Verified by the reviewer in the worktree at `66e2d1a` (nothing checked out): the diff since round 2 touches only the two test files and the intent folder; `npm run verify` exit 0 (kit `pass 373, fail 0`, ruff clean, pytest `172 passed, 11 skipped`); `npm run check:intent` FAIL with only the owed live check; with `MOVIELENS_DIR` at the real data (read-only) `uv run pytest -q` `183 passed`; `sdlc:scan` `sampled: no`; the fixture measured with a throwaway script (`n_items` 31; 29 items rated overall and 28 in train; unrated idx 29 and 30; decile `[1, 2, 3, 8]` at n = 31 and 32, `[1, 2, 3]` at 26, 28, 29 and 30); all 12 mutants through the guarded harness; no remote; every commit on `main` since the merge base touches only `intents/`.

**Coordinator, re-run** (worktree at `66e2d1a`, `git status --short` clean after):
- `npm run verify`: kit tests, ruff clean, `172 passed, 11 skipped`: matches the reviewer and the implementer.
- `npm run check:intent`: FAIL only for the owed live check: matches.
- X7, X8, X5, X9, E4, E10, E3, E6, E11: each killed without `MOVIELENS_DIR` (`3 failed, 169 passed, 11 skipped`); B3 and M31: killed (`1 failed, 171 passed, 11 skipped`): match.
- X10 (`explore.py:78`, `dataset.n_items + 1`): survives (`172 passed, 11 skipped`): matches.

Taken on trust: nothing quoted here.

# Round 2 (history)


- verdict: rework
- tier: reviewed
- reviewed-commit: ee7efa096f6b6971ec4e4669890e970578431bbe
- round: 2
- sampled: no
- run: auto
- live-check: owed

The tier stays **reviewed**, and a tier is never lowered. Round 1 raised it
through input 3 (its HIGH finding); this round's own HIGH finding sets it again.
`review_tier:` is empty and the paths alone would give attested. `npm run
sdlc:scan -- --sample-due auto --exclude 4`: `sampled: no`. `konmari: skip` is
the owner's choice, not a finding.

### Passes
| # | Pass | Result |
| --- | --- | --- |
| 1 | Intent and plan match | pass. The rework touches only the round-1 findings: tests, and one comment in `metrics.py`. Production code is unchanged apart from that comment. The existing tests are unchanged except the two edits round 1 asked for (the `baseline_block` fixture, and `users=np.arange(999)`). `stats.summarize` now agrees with `top_decile_items` by test, as the plan required. |
| 2 | Type check | FAIL. The only error is the owed live check, which is the owner's to clear, not rework. |
| 3 | Behaviour against the spec | pass. No behavioural code changed since round 1; real data still prints the committed block. |
| 4 | Tests prove the behaviour | findings (1). All 7 round-1 mutants are now killed without data. A new survivor group was found on `explore.py:78`. |
| 5 | Conventions | pass |
| 6 | Numbers in prose | findings (1) |
| 7 | Documentation | pass. README and CLAUDE.md are untouched by the rework and still accurate. |
| 8 | Guardrails and hygiene | pass. Ruff clean; `import random` is stdlib (no new dependency); fixtures synthetic; no secrets. |
| 9 | Repository-specific footguns | pass (the list is empty) |
| 10 | Architecture | pass. Principle 5 is met (the test the plan required for the `stats.summarize` decile exists); principle 11 is met (`popularity_share` has its comment). |

### Type check
```
> movie-recommender@0.0.0 check:intent
> node scripts/check-intent.mjs

type-check: FAIL (intent 4, feature)
  error: A live check is owed and not recorded. Do the steps in intents/4-metrics-popularity-baseline/review.md → ## Live check, then set live_checked: <date> in intents/4-metrics-popularity-baseline/metadata.yml.
  note:  10 file(s), 805 line(s) changed outside intents/.
```
exit 1. The only error is the owed live check (the owner's to clear, not a rework finding).

### Findings
- **HIGH** `src/movie_recommender/explore.py:78` (second argument of `top_decile_items`) and `tests/test_explore.py:180`: no test proves that the decile is taken over the whole catalogue (spec I4 and B7: "the 10% most popular is of the catalogue"). The new fixture has a catalogue of exactly 30 items, so `ceil(n/10)` is 3 for any count from 21 to 30; the fixture's train period rates 28 items and the whole data rates 29, so a wrong count gives the same decile. On the real data, Popularity is 1.0000 for any decile size of at least 98 items. Three mutants survive both without and with `MOVIELENS_DIR` (183 passed): **X7** `top_decile_items(split.train, split.train["item_idx"].nunique())`; **X8** `top_decile_items(split.train, dataset.ratings["item_idx"].nunique())`; **X5** `top_decile_items(split.train, dataset.n_items - 5)`. The production code is correct, but the spec rule it wires in is unproven at this line. **Needs rework:** in the `baseline_block` fixture, make the catalogue 31 items (`for i in range(1, 32)` at `tests/test_explore.py:180`, so item 31 is unrated and the decile is 4), then confirm X7, X8 and X5 die without data. The reviewer ran exactly this change: the suite stays green (172 passed, 11 skipped) and X7, X8 and X5 each fail in `test_baseline_prints_baseline_block` and the two baseline write tests.
- **LOW** `tests/test_baseline.py:77-78`: two claims in the new test's comments are wrong. "13 unrated": the fixture rates items {0, 3, 6, 9, 12, 15, 18} once and item 5 twice, which is 8 rated items, so 12 are unrated, and the `expected` list itself has 12 unrated entries. "NumPy's default sort is only stable up to 16 elements": not true on this machine (NumPy 2.5.5): over 300 random arrays of values 0–2, `argsort(-a, kind="quicksort")` differed from `kind="stable"` in 32 of length 4, 143 of length 6 and 300 of length 13 or more, and a 16-item version of the same test also kills B3. The test itself is sound; only the comment misleads (round 1's review made the same claim). **Needs rework:** say 12 unrated, and replace the sentence with something like "NumPy's default quicksort does not keep ties in index order (it reorders them even in small arrays on NumPy 2.5), so the ranking needs kind="stable"."

#### Mutation results (pass 4)
Each run used the full pytest suite without `MOVIELENS_DIR`, with a harness that asserted the file changed and restored it from a byte copy.
- Round-1 mutants, all killed: **E3** `explore.py:73` `K` → `5` in `recommend_popular`; **E4** `explore.py:78` `top_decile_items(dataset.ratings, …)`; **E6** `explore.py:80` `K` → `5` in `evaluate`; **E10** `explore.py:78` `top_decile_items(split.val, …)`; **E11** `explore.py:77` `dataset.genres * 0` (each fails `test_baseline_prints_baseline_block`, `test_baseline_write_creates_file_with_baseline_markers` and `test_baseline_write_again_keeps_outside_text_and_other_blocks`); **B3** `baseline.py:14` `kind="quicksort"` (killed by `test_baseline.py::test_ranking_tie_order_with_many_items`); **M31** `metrics.py:139` (round 1 said `:137`) `{len(eval_set.users):,}` (killed by `test_metrics.py::test_render_results_markdown_exact`).
- Tautology checks (weakening the new tests revives the mutant): E4 survives when item 29 is rated by only 2 users, or when item 29's ratings sit in train, so "most rated overall ≠ most rated in train" is load-bearing; E11 survives when every item's genres are `[]` or identical `[1, 2]`, so the mixed genres are load-bearing; M31 survives with `users=np.arange(1234)`; the agreement test needs distinct counts; B3 is still killed when the tie test is cut to 16 items; E3 and E6 are still killed when only items 1–5 plus item 29 are rated.
- Fixture properties measured: 30 items, 179 ratings (train 144, val 18, test 17); item idx 28 is most rated overall with 0 train ratings; train counts unequal (0–11); all 30 genre rows distinct; 4 validation users scored (the fixture asserts at least 2); the block reads `0.7500 | 0.2835 | 0.5333 | 0.8267 | 0.2500 | 4 | 0`; E4 gives popularity 0.1500, E10 0.0750, E3 and E6 recall 0.1250, E11 diversity 0.0000. The tie test has 20 items with ties; the agreement test has 12 items with distinct counts and asserts a 2-item head.
- Stats mutants against the new agreement test (`stats.py:55-56`), all killed: S1 `n_items // 10`, S2 `argsort(per_item…)`, S3 `top_n + 1`.
- Extra wiring mutants on `explore.py`, killed: X1 coverage `n_items - 1`; X2 header `K` → `5`; X3 recommend from `dataset.ratings`; X4 recommend from `split.val`; X6 `--baseline` writing between the split markers.
- **Surviving (must be killed by the rework, without `MOVIELENS_DIR`):** **X7**, **X8**, **X5** (`explore.py:78`, `dataset.n_items` replaced as above); each also survives with data. Round 1's M19 and M20 remain equivalent and were not re-run.

#### Round 1 findings: resolution
- HIGH `explore.py:78` popular set from train only (E4): resolved (the rich fixture kills E4 without data).
- MEDIUM `baseline_block` wiring proven only with data (E3, E6, E10, E11): resolved; the catalogue-size argument on the same line is the new HIGH above.
- MEDIUM AC7 tie order (B3): resolved by `test_ranking_tie_order_with_many_items`; its comment is wrong (new LOW).
- MEDIUM the plan's "agrees by test" for `stats.summarize`: resolved by `test_decile_share_agrees_with_top_decile_items`.
- LOW M31: resolved. LOW `popularity_share` comment: resolved (`metrics.py:59-60`).
- Nit, `notes/results.md` header wording: unchanged, still the owner's call.

### Not checked
- The round-1 mutants killed in round 1 (M1–M30, B1–B7, E1–E12) were not re-run one by one: production code is unchanged and the existing tests are unchanged except the two edits round 1 asked for. The 7 survivors plus the new wiring mutants X1–X8 were re-run instead.
- Whether the 20-item tie test would also catch a platform whose quicksort keeps small arrays stable (depends on the NumPy build and CPU).
- The `baseline_block` fixture builds its expected block with the same library functions (`time_split`, `evaluate`, …), not with hand values: it proves the wiring, not the formulas, which are pinned by hand values in `test_metrics.py`.
- That `--baseline` never reads test-period rows is still checked only by reading the code; rows leaking through `split.test` are caught by no no-data test beyond E4 and X3.
- No end-to-end suite exists, so none was run.

### Live check
- owed: rule 1. `src/movie_recommender/explore.py` has a `main()` and gains the `--baseline` mode.
- steps:
  1. In the main checkout after the rework is merged (data in `data/ml-100k`), run `uv run python -m movie_recommender.explore --baseline`.
  2. Compare the printed table with the block between `<!-- baseline:begin -->` and `<!-- baseline:end -->` in `notes/results.md`.
  3. Run `uv run python -m movie_recommender.explore --split --baseline`.
- you should see:
  - Step 1 prints a header row, an alignment row and the row `| popularity | 0.0961 | 0.1117 | 0.0434 | 0.8271 | 1.0000 | 69 | 116 |`, identical to the block in `notes/results.md`.
  - Step 3 exits with `error: argument --baseline: not allowed with argument --split`.
  - `git status` stays clean, because nothing is written without `--write`.

### Verified myself vs. taken on trust
Verified by the reviewer in the worktree at `ee7efa0`: `npm run verify` exit 0 (kit 373/373, ruff clean, pytest `172 passed, 11 skipped`); `npm run check:intent` FAIL with only the owed live check; with `MOVIELENS_DIR` at the real data (read-only) `uv run pytest -q` `183 passed`; `explore --baseline` on the real data printed exactly the committed block, and `--split --baseline` gave the argparse error; `sdlc:scan` `sampled: no`; every mutant above through an out-of-repo harness (byte-exact backup, `git diff --quiet` guard, restore, assertion after restore; no `git checkout --`); X5, X7 and X8 were also run with data and survived; the fixture properties and the quicksort-stability counts were measured with throwaway scripts; the plan's Progress numbers check out. Nothing is pushed (no remote); `main` has gained only `intents/` commits since the branch base; `status: in-review` is set.

**Coordinator, re-run** (worktree at `ee7efa0`, `git status --short` clean after):
- `npm run verify`: kit tests, ruff clean, `172 passed, 11 skipped`: matches the reviewer and the implementer.
- `npm run check:intent`: FAIL only for the owed live check: matches.
- E3, E4, E6, E10, E11: each killed without `MOVIELENS_DIR` (`3 failed, 169 passed, 11 skipped`); B3 killed (`1 failed, 171 passed, 11 skipped`); M31 at `metrics.py:139` killed (`1 failed, 171 passed, 11 skipped`): match.
- X7, X8, X5 (`explore.py:78`): each survives (`172 passed, 11 skipped`): match.

Taken on trust: nothing quoted here.

# Round 1 (history)


- verdict: rework
- tier: reviewed
- reviewed-commit: 254de6d0b8f7381db98ab9c118d99962b2b31441
- round: 1
- sampled: no
- run: auto
- live-check: owed

The paths alone (`src/movie_recommender/{metrics,baseline,explore}.py`,
`tests/**`, `notes/`, `README.md`) would make this **attested**; `review_tier:`
is empty. Input 3 raises it to **reviewed** because of the HIGH finding, so
after the rework the owner reads the diff. `npm run sdlc:scan -- --sample-due
auto --exclude 4`: `sampled: no`. `konmari: skip` is the owner's choice, not a
finding.

### Passes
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

### Type check
```
> movie-recommender@0.0.0 check:intent
> node scripts/check-intent.mjs

type-check: PASS (intent 4, feature)
  note:  9 file(s), 761 line(s) changed outside intents/.
```
exit 0

### Findings
- **HIGH** `src/movie_recommender/explore.py:78`: no test proves that the "popular" set is computed from train only (spec B7, I4, B11). Mutant E4 (`top_decile_items(split.train, …)` → `top_decile_items(dataset.ratings, …)`, so validation and test rows feed the evaluation) survives both with and without `MOVIELENS_DIR`. In the `test_explore.py` fixture every item gets equal counts, so the decile is the same whichever frame is used, and on the real data Popularity stays 1.0000 either way. **Needs rework:** give the `baseline_block` fixture in `tests/test_explore.py` (or a new `baseline_block` test) ratings whose most-rated item in train differs from the most-rated item over all periods, and enough items that the Popularity cell changes. Then confirm E4 dies without data.
- **MEDIUM** `src/movie_recommender/explore.py:73,77,78,80` and `tests/test_explore.py:155-175`: the rest of the `baseline_block` wiring is proven only by `test_baseline_real.py::test_notes_block_equals_generated_output` (needs_data), which skips in every fresh worktree, so `npm run verify` there passes with these mutants in place: E3 (the `K` passed to `recommend_popular` → 5), E6 (the `k` passed to `evaluate` → 5), E10 (the decile computed on `split.val`), E11 (`dataset.genres * 0`). The cause is the 4-item, equal-count fixture: with K = 10 every user's list holds the whole catalogue whatever the cut-off. **Needs rework:** use the same richer fixture as the HIGH finding (more than K + 1 items, unequal counts, mixed genres), so that E3, E6, E10 and E11 also die without data.
- **MEDIUM** `src/movie_recommender/baseline.py:14` (the reviewer cited `:153`) and `tests/test_baseline.py:19`: the AC7 tie rule (ties go to the lower index) is proven only by the needs_data snapshot. Mutant B3 (`kind="stable"` → `kind="quicksort"`) survives the no-data suite. NumPy's quicksort is stable on arrays of 16 or fewer elements, and the fixture has 6 items; with 17 or more items and ties quicksort's order differs from stable. **Needs rework:** add a `popularity_ranking` test with at least 17 items and tied counts (for example 20 items with every third rated once), asserting the exact order.
- **MEDIUM** `intents/4-metrics-popularity-baseline/plan.md` ("Where this goes") and `src/movie_recommender/stats.py:53-54` (principle 5, pass 1): the approved plan accepts that `stats.summarize` keeps its own `argsort(-per_item, kind="stable")[: -(-n//10)]`, on the condition that its decile "agrees by test, not by sharing code". No such test exists. Progress says "agrees by definition; AC11 pins 169 items", but 169 only pins the ceil, not which items. **Needs rework:** add a test that on a fixture with distinct counts and at least 11 items, `summarize(ds).top_decile_share` equals the share of ratings held by `top_decile_items(ds.ratings, n)`.
- **LOW** `tests/test_metrics.py:264-282`: mutant M31 (`metrics.n_users` → `len(eval_set.users)` in `metrics.py:137`) survives, because the fixture uses 1,234 for both. The two are equal on real data today. **Needs rework:** give `EvalSet.users` a length different from `Metrics.n_users` in `test_render_results_markdown_exact`.
- **LOW** `src/movie_recommender/metrics.py:57-61`: `popularity_share` divides a short list by its own length, not by `k`. Its test (`test_share_short_list_divides_by_its_length`) shows this is deliberate, and it is a reasonable reading of "scored as it is (no padding)", but it has no code comment (principle 11). No difference on real data, where every list has 10 items. Worth a look.
- Nit, no action: `notes/results.md`'s header line says "the text outside the markers is mine", but the implementer wrote that text; the owner may want to reword it.

Not findings: `recommend_popular` raising `ValueError` for `k < 1` is unplanned but small, enforces the spec's "k is a positive integer", is tested, and is acceptable scope. Mutants M19 and M20 (`int(user)` and `int(item)` removed in `relevant_by_user`) survive but are equivalent: pandas already yields Python ints there.

#### Mutation results (pass 4)
50 mutants, each followed by the full pytest suite twice (without data and with `MOVIELENS_DIR`).
- Killed: `metrics.py` M1–M18, M21–M30 (lines 22–137); `baseline.py` B1, B2, B4–B7 (lines 152–173); `explore.py` E1, E2, E5, E7, E8, E9, E12.
- Survived both runs: **E4** `explore.py:78`; **M31** `metrics.py:137`; M19 and M20 `metrics.py:77` (equivalent).
- Survived only without data (killed with data by `test_notes_block_equals_generated_output`): **B3** `baseline.py`; **E3** `explore.py:73`; **E6** `explore.py:80`; **E10** `explore.py:78`; **E11** `explore.py:77`.

Mutants the rework is expected to kill, without `MOVIELENS_DIR`: E4, E3, E6, E10, E11, B3, M31.

### Not checked
- The owner's own run of `explore --baseline` in a terminal (the live check below).
- That `--baseline` never reads test-period rows was checked only by reading the code: `split_and_val` builds `split.test`, and `baseline_block` never uses it. No test pins it (see the HIGH finding).
- `evaluate` with NumPy-array recommendation lists is exercised only on real data (through `recommend_popular`, which returns lists) and in `recall_at_k`'s numpy test. Lists with duplicate items are outside the spec and were not probed.
- Mutants beyond the 50 run: the `explore --split` and default branches are unchanged apart from using the `split_and_val` helper (E2 killed).
- No end-to-end suite exists, so none was run.

### Live check
- owed: rule 1. `src/movie_recommender/explore.py` has a `main()` and gains the `--baseline` mode.
- steps:
  1. In the main checkout after the rework is merged (data in `data/ml-100k`), run `uv run python -m movie_recommender.explore --baseline`.
  2. Compare the printed table with the block between `<!-- baseline:begin -->` and `<!-- baseline:end -->` in `notes/results.md`.
  3. Run `uv run python -m movie_recommender.explore --split --baseline`.
- you should see:
  - Step 1 prints a header row, an alignment row and one row reading `| popularity | 0.0961 | 0.1117 | 0.0434 | 0.8271 | 1.0000 | 69 | 116 |`, identical to the block in `notes/results.md`.
  - Step 3 exits with an argparse error containing "not allowed with".
  - `git status` stays clean, because nothing is written without `--write`.

### Verified myself vs. taken on trust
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

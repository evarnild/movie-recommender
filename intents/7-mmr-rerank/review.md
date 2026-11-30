<!-- generated-by: movie-recommender/review@0.3.0 -->
# §7 review — Step 6: diversity re-ranking with MMR

verdict: attest
tier: attested
reviewed-commit: 09e0328
round: 2
sampled: no
run: auto
live-check: owed

Round 2 re-reviews the rework (`937cb4d..09e0328`: `tests/test_rerank.py`, `README.md` and the plan's Progress; `git diff 937cb4d..HEAD -- src` is empty). All six round-1 "Needs rework" items are fixed as stated; R3, R10 and R11 now die in the no-data suite, each in the test written for it. The tier is unchanged (paths alone, attested); no finding is HIGH or CRITICAL. KonMari is skipped (`konmari: skip`, the owner's standing choice). Sample check unchanged: nth attested auto change = 2, every 3, sampled: no.

## Passes (round 2 scope: the rework)

| # | Pass | Result |
| --- | --- | --- |
| 1 | Intent and plan match | pass: tests, README and Progress only |
| 2 | Type check | FAIL on one error only: the owed live check (the owner's to clear, not rework) |
| 3 | Behaviour against the spec | unchanged (no source change) |
| 4 | Tests prove the behaviour | pass; two weaker mutant variants survive (LOW, below) |
| 5 | Conventions | pass |
| 6 | Numbers in prose | pass; one LOW (stale counts in an older Progress entry) |
| 7 | Documentation | pass: the README line matches `explore.py` and `config.py` |
| 8 | Guardrails and hygiene | pass |
| 9 | Footguns | pass |
| 10 | Architecture | unchanged |

## Type check

```
> node scripts/check-intent.mjs
type-check: FAIL (intent 7, feature)
  error: A live check is owed and not recorded. Do the steps in intents/7-mmr-rerank/review.md → ## Live check, then set live_checked: <date> in intents/7-mmr-rerank/metadata.yml.
  note:  18 file(s), 1198 line(s) changed outside intents/.
exit: 1
```

The only error is the owed live check (round 1 had no `review.md`, so it passed then).

## Round-1 items, re-checked

1. **MEDIUM R11 / R10: fixed.** `test_invalid_arguments_raise` is parametrised on `(kwargs, message)` with `match=` on the function's own messages, plus the case `({"scores": [1.0]}, "1 scores for 5 candidates")`.
2. **MEDIUM R3: fixed.** `test_normalise_rejects_empty_and_2d` (`match="non-empty 1-D"`, for `[]` and `[[1.0, 2.0]]`).
3. **LOW comment `(-.05 vs -.25)`: fixed.**
4. **LOW comment "read but never used at lam = 1": fixed.**
5. **LOW plan.md Progress: fixed** (9 tests in `test_plots.py`; four labels overlap near (0.793, 0.0874)).
6. **LOW `README.md:24`: fixed**, accurate against `explore.py:233-238, 266` and `config.py:20`.

The round-1 "worth a look" items are unchanged and stay for the owner at the live check: the `lambda` header (`metrics.py:186`), the `--figure` parser error (`explore.py:237-238`), the four overlapping labels, and the wiring remark on `test_explore_mmr.py` / `test_mmr_real.py`.

## New findings

- **LOW** `tests/test_rerank.py:188-211` — mutant **R11b** survives (`rerank.py:74`, `if len(scores) != m:` → `if len(scores) < m:`): no case passes more scores than candidates; under the mutant numpy's broadcasting error is raised instead of the function's own. Spec B6 requires only a `ValueError`, so it holds. Optional one-line fix: add `({"scores": [1.0, .9, .5, .2, .1, .0]}, "6 scores for 5 candidates")`. Not rework.
- **LOW** `tests/test_rerank.py:24-27` — mutant **R3c** survives (`rerank.py:15`, `values.ndim != 1` → `values.ndim > 1`); the two differ only for 0-D (scalar) input (`ValueError` vs `TypeError` from `len()`), outside the function's contract (a sequence). Effectively equivalent. Not rework.
- **LOW** `plan.md` Progress ("Shipped" entry) still says "31 in `test_rerank.py`" and "352 passed, 0 skipped"; after the rework these are 33 and 354 (the entry was true at 9019e9b). Not rework.

## Mutation results (pass 4)

17 mutants on `rerank.py`, each against the full no-data suite on a `git archive HEAD` copy (baseline 330 passed, 24 skipped; the reviewer's first run was invalid because the copied venv imported the worktree, and was redone with `uv run --frozen python -m pytest` in the copy).

- **Killed:** R3 (`rerank.py:15` → `if False:`), R10 (`rerank.py:72` → `if False:`), R11 (`rerank.py:74` → `if False:`); extras R3a, R3b, R3m, R11a, R11c, R10a, Rk, Rk2, Rlam, Rlam2, Rsim, Rsim2.
- **Survived:** R11b and R3c (both LOW, above).
- Round-1 survivors P9 (`plots.py:51`, cosmetic) and E3 (`explore.py:163`, equivalent) were not re-run: no source change.

## Not checked

- The PNG and notes: not touched by the rework, so not re-viewed this round.
- Whether the `λ` header fails on a cp1252 console (on trust, as in round 1).
- The four-label overlap is taken from round 1's inspection.

## Live check

**Owed** (unchanged): rule 1 (`explore.py` gains the `--mmr` mode) and rule 3 (a new figure only a person can judge). In PowerShell, in `C:\Users\eric\src\movie-recommender-wt\7-mmr-rerank`:

1. `$env:MOVIELENS_DIR = "C:\Users\eric\src\movie-recommender\data\ml-100k"`
2. `uv run python -m movie_recommender.explore --mmr --figure $env:TEMP\mmr_fig.png` (about 17 s; `--figure` leaves the committed PNG untouched; writes the gitignored `checkpoints\mf_bpr.pt`)
3. Compare the printed block with the text between `<!-- mmr:begin -->` and `<!-- mmr:end -->` in `notes\results.md`.
4. Open `$env:TEMP\mmr_fig.png` and `notes\accuracy_vs_diversity.png`.
5. Run step 2 again.

You should see: a printed block identical to the committed one (genre λ = 0.5: Recall@10 0.0783, Diversity 0.8875, −0.9; embedding λ = 0.5: 0.0980, +1.1; last lines "Users evaluated: 69" and "Users dropped (not in train): 116"); the same numbers on the rerun; a blue genre curve from about (0.793, 0.087) to about (0.888, 0.078) and an orange embedding curve rising almost vertically to about (0.793, 0.098); each marker labelled "λ = x, y%".

Then decide: whether the four overlapping labels near (0.793, 0.0874) are acceptable; whether to accept the `lambda` (not `λ`) column header; and whether `--figure` without `--mmr` being a parser error is in scope (`uv run python -m movie_recommender.explore --rank --figure x.png` should exit with "--figure only goes with --mmr").

## Verified myself vs. taken on trust

Verified by the reviewer:
- `git rev-parse HEAD` = 09e0328 on `feat/7-mmr-rerank`; `main` does not contain fb8cf96; no remote.
- `git diff 937cb4d..HEAD` read in full: no `src/` change, no change to `notes/`, `test_explore_mmr.py` or `test_mmr_real.py`.
- `npm run verify` (no data): exit 0, 330 passed, 24 skipped; `check:intent`: only the owed live check; with `MOVIELENS_DIR`: 354 passed, 0 skipped.
- README line against `explore.py` and `config.py`; `test_plots.py` has 9 tests.
- 17 mutants as listed; the worktree was never mutated.

Verified by the coordinator, re-run:
- **Coordinator, re-run:** `npm run verify` in the worktree at 09e0328: exit 0, 330 passed, 24 skipped (matches the reviewer).
- **Coordinator, re-run:** `npm run check:intent`: FAIL with only the owed-live-check error (matches the reviewer).
- **Coordinator, re-run:** mutants R3, R10, R11 (in the worktree, restored by copy, `git status --short` clean afterwards, no `MOVIELENS_DIR`): all three KILLED (R3: 1 failed; R10: 1 failed; R11: 1 failed). R11b and R3c: SURVIVED (45 passed), as reported.

Taken on trust: the cp1252 claim; that the committed PNG was produced by this code; the four-label overlap (round 1's inspection).

# Round 1 (history)

## §7 review round 1 — Step 6: diversity re-ranking with MMR

verdict: rework
tier: attested
reviewed-commit: 937cb4d
round: 1
sampled: no
run: auto
live-check: owed

The tier is set by paths alone. The diff touches `src/movie_recommender/**` (none of it on the Reviewed list), `tests/**`, `docs/**`, `notes/**`, `README.md` and `CLAUDE.md`. `review_tier:` is empty and no finding is HIGH or CRITICAL. `npm run sdlc:scan -- --sample-due auto --exclude 7`: nth attested auto change = 2, every 3, sampled: no.

## Passes

| # | Pass | Result |
| --- | --- | --- |
| 1 | Intent and plan match | pass (small unplanned additions noted below) |
| 2 | Type check | pass |
| 3 | Behaviour against the spec | pass, with one wording deviation for the owner to ratify (B10 header says `lambda`, not `λ`) |
| 4 | Tests prove the behaviour | findings (2) |
| 5 | Conventions | pass |
| 6 | Numbers in prose | findings (2, LOW) |
| 7 | Documentation | pass (one LOW) |
| 8 | Guardrails and hygiene | pass: ruff clean, no new dependency (matplotlib was declared), the PNG holds aggregates only |
| 9 | Repository-specific footguns | pass (the list is empty) |
| 10 | Architecture | pass: `plots` registered in the io layer in `tests/architecture_check.py`, `docs/architecture.md` and the CLAUDE.md map; `rerank` pure; `mmr_rows` in the entry layer only assembles candidates |

## Type check

```
> node scripts/check-intent.mjs
type-check: PASS (intent 7, feature)
  note:  18 file(s), 1191 line(s) changed outside intents/.
exit: 0
```

## Findings

- **MEDIUM** `src/movie_recommender/rerank.py:74` — mutant **R11** survived: `if len(scores) != m:` → `if False:`. `test_invalid_arguments_raise[kwargs4]` still passes because numpy raises its own `ValueError` when it broadcasts 2 against 5 scores; a length-1 `scores` broadcasts silently. Spec B6 is not proven.
  **Needs rework:** give each case in `test_invalid_arguments_raise` a `match=` on the function's own message, and add the case `{"scores": [1.0]}`. Mutant **R10** (`rerank.py:72`, `if m == 0:` → `if False:`) survives for the same reason and should die with `match=`.
- **MEDIUM** `src/movie_recommender/rerank.py:15` — mutant **R3** survived: `if values.ndim != 1 or len(values) == 0:` → `if False:`. No test calls `normalise_scores` with empty or 2-D input; 2-D input silently min-max scales the whole matrix.
  **Needs rework:** add `test_normalise_rejects_empty_and_2d` expecting `ValueError` with `match="non-empty 1-D"` for `[]` and `[[1.0, 2.0]]`.
- **LOW** `tests/test_rerank.py:123` — a hand calculation in a comment is wrong ("-.1 vs -.25"; under the sum c1 scores .4 − .5·.9 = −.05).
  **Needs rework:** change it to "(-.05 vs -.25)".
- **LOW** `tests/test_rerank.py:138` — the comment "never read at lam = 1" is false since 9019e9b (the penalty update reads `sim[:, best]` every round; it never enters the objective).
  **Needs rework:** change it to "read but never used at lam = 1".
- **LOW** `intents/7-mmr-rerank/plan.md` Progress — "8 in `test_plots.py`" is 9; and "the lambda = 1.0 labels of the two curves overlap" understates it: four labels collide near (0.793, 0.0874) (genre 1.0, embedding 1.0, 0.9 and 0.8).
  **Needs rework:** change 8 to 9 and name the four labels (Progress is below the marker; the implementer may edit it).
- **LOW** `notes/accuracy_vs_diversity.png` — three coverage labels (embedding λ = 1.0, 0.9, 0.8: 12.4%, 12.7%, 13.0%) are illegible because of that overlap. Spec B11 is met literally (every marker is annotated). A presentation choice, not rework: **worth a look**, the owner judges it at the live check.
- **LOW** `src/movie_recommender/metrics.py:186-187` — the column header is `lambda`, spec B10 and AC8 say `λ` (cp1252 console raises `UnicodeEncodeError`; recorded in Progress; the figure keeps the Greek letter). **Worth a look:** the owner ratifies the deviation.
- **LOW** `src/movie_recommender/explore.py` — `--figure` without `--mmr` is a parser error (not in the plan; tested, mutant E15 killed). **Worth a look:** the owner accepts it as scope.
- **LOW** `README.md:24` documents `--mmr` but not `--figure PATH`. **Worth a look.**
- **LOW** `tests/test_explore_mmr.py` (`test_lambda_one_is_the_plain_top_ten_…`) asserts on the test's own `_expected` rows, and `tests/test_mmr_real.py` (`test_every_reranked_list_has_ten_warm_unseen_items`) rebuilds the candidate wiring instead of running it; the explore-level claim is proved only transitively through block equality. **Worth a look.**

Deviations judged legitimate: `config.figure_path()` (no module other than `config` hard-codes a path); a bare `Figure` + `FigureCanvasAgg` without pyplot (mutant P4 confirms the test checks it); the new test file `tests/test_explore_mmr.py`; `-0.0` shown as `+0.0` (mutant M2 killed).

## Mutation results (pass 4)

67 mutants, each against the full no-data suite on a `git archive HEAD` copy; baseline 328 passed, 24 skipped.

- **Survived:** R3 `rerank.py:15`; R10 `rerank.py:72`; R11 `rerank.py:74` (the rework should kill all three); P9 `plots.py:51` (`figure.tight_layout()` deleted, cosmetic layout); E3 `explore.py:163` (`model.eval()` deleted — **equivalent**: `load_model` already returns `eval()` and the model has no dropout or batch norm).
- **Killed:** R1, R2, R4–R9, R12–R23; M1–M7; P1–P8, P10, P11; C1; E1, E2, E4–E22.
- Every wiring line in `explore.py` that the plan lists is killed by a no-data test.

## Not checked

- The PNG's legibility on the owner's screen (viewed once; a person judges it, live-check rule 3).
- Byte-for-byte reproducibility of the PNG across matplotlib versions (deliberately not tested).
- The `UnicodeEncodeError` claim behind the `lambda` header (no cp1252 console print was run).
- The prose in `notes/results.md` was checked by reading it against the block; no test can check prose.
- `needs_data` tests do not run in `npm run verify` (no data in the worktree); the reviewer ran them separately (5 in `test_mmr_real.py`; 352 passed overall).

## Live check

**Owed:** rule 1 (`explore.py` gains the `--mmr` mode) and rule 3 (a new figure only a person can judge). Run after the rework, in PowerShell, in `C:\Users\eric\src\movie-recommender-wt\7-mmr-rerank`:

1. `$env:MOVIELENS_DIR = "C:\Users\eric\src\movie-recommender\data\ml-100k"`
2. `uv run python -m movie_recommender.explore --mmr --figure $env:TEMP\mmr_fig.png` (about 17 s; `--figure` keeps the committed PNG untouched; writes the gitignored `checkpoints\mf_bpr.pt`)
3. Compare the printed block with the text between `<!-- mmr:begin -->` and `<!-- mmr:end -->` in `notes\results.md`.
4. Open `$env:TEMP\mmr_fig.png` and `notes\accuracy_vs_diversity.png`.
5. Run step 2 again.

You should see: a printed block identical to the committed one (genre λ = 0.5: Recall@10 0.0783, Diversity 0.8875, −0.9; embedding λ = 0.5: 0.0980, +1.1; last lines "Users evaluated: 69" and "Users dropped (not in train): 116"); the same numbers on the rerun; a blue genre curve from about (0.793, 0.087) to about (0.888, 0.078) and an orange embedding curve rising almost vertically to about (0.793, 0.098); each marker labelled "λ = x, y%". Decide whether the overlapping labels near (0.793, 0.0874) are acceptable. `uv run python -m movie_recommender.explore --rank --figure x.png` should exit with "--figure only goes with --mmr".

## Verified myself vs. taken on trust

Verified by the reviewer:
- `git rev-parse HEAD` = 937cb4d on `feat/7-mmr-rerank`; `main` does not contain 9019e9b; no remote.
- `npm run verify` exit 0 (328 passed, 24 skipped); `npm run check:intent` PASS; `uv run ruff check src tests` clean.
- With `MOVIELENS_DIR` set: `tests/test_mmr_real.py` 5 passed, full suite 352 passed (twice, so deterministic).
- `explore.main(["--mmr", "--figure", <scratch>], …)` on real data took 16.9 s and printed the committed block (CRLF differences only); unrounded recall changes back the block; λ = 1.0 rows equal the committed MF (BPR) rank row; the notes quote only numbers in the block.
- All 67 mutants run as listed; the worktree was never mutated.

Verified by the coordinator, re-run:
- **Coordinator, re-run:** `npm run verify` in the worktree at 937cb4d: exit 0, 328 passed, 24 skipped (matches the reviewer).
- **Coordinator, re-run:** `npm run check:intent`: PASS (intent 7, feature).
- **Coordinator, re-run:** mutants R3, R10 and R11 (restored by copy, `git status --short` clean afterwards), each against `tests/test_rerank.py` and `tests/test_explore_mmr.py` without `MOVIELENS_DIR`: all three SURVIVED (43 passed), as reported.

Taken on trust: that the `λ` header fails on the cp1252 console; that the committed PNG was produced by this code (its data matches the block and a test confirms a valid PNG; the bytes were not compared).

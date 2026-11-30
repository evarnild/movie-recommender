<!-- generated-by: movie-recommender/review@0.3.0 -->
# §6 review — Step 5: from rating prediction to ranking (MSE vs BPR)

verdict: escalate
tier: reviewed
reviewed-commit: 7ca6bffcd1db9b43b305e91f39a16c41b495b985
round: 2
sampled: no
run: auto
live-check: owed

The tier comes from the path table, "by meaning": `src/movie_recommender/train.py`
loads checkpoints with `torch.load`. `review_tier:` is empty. Round 1's HIGH
finding also escalated it, and a tier is never lowered. No finding this round
needs rework, so the verdict is `escalate`: the owner reads the diff.
`npm run sdlc:scan -- --sample-due auto --exclude 6`: `sampled: no` (and the
verdict is not attest anyway). `konmari: skip` is the owner's choice, not a
finding.

## Passes
| # | Pass | Result |
| --- | --- | --- |
| 1 | Intent and plan match | pass. `git diff acbcda8..HEAD -- src/ scripts/ pyproject.toml uv.lock README.md CLAUDE.md` is empty, so no production code changed since round 1. The rework commits touch only what the round-1 findings named: `a1c598d` touches `tests/test_{train,ranking,explore,metrics,rank_real}.py`; `0ce1212` touches `notes/results.md`, `docs/architecture.md` and the plan Progress count; `c0e24c7` touches `tests/test_ranking.py` and Progress; the other commits touch only metadata or review. `plan.md` above `## Progress` is byte-identical to `main`. The branch is 1 commit behind `main` (the same plan edit as the branch's `a497703`), and `git merge-tree --write-tree main HEAD` merges cleanly. |
| 2 | Type check | pass. The only error is the owed live check (below). |
| 3 | Behaviour against the spec | pass. B1–B12 are unchanged since round 1 (no `src/` diff). B13 now discloses the epoch selection (the owner's option (a)), still says "Nothing was tuned", and quotes only numbers in the `rank` block. |
| 4 | Tests prove the behaviour | pass. All 16 round-1 targets are killed without data, each by a named new test, and test weakening shows each new assertion is load-bearing (see Mutants). |
| 5 | Conventions | pass. The new tests use fixtures and spies only, no real data and no network. |
| 6 | Numbers in prose | pass. Every number in "What the ranking comparison says" (`notes/results.md:51-63`) is in the `rank` block: 0.0961, 0.1117, 0.0434, 0.8271, 1.0000, 0.0467, 0.0584, 0.0999, 0.7988, 0.5884, 0.0874, 0.1187, 0.1243, 0.7934, 0.8391, 69 and 116. The RMSE pair is gone ("see the RMSE in the block above"). Progress says "270 passed, 19 skipped" for the rework (reproduced). |
| 7 | Documentation | pass. `docs/architecture.md:24` principle 1 now lists `ranking`, and so do `docs/architecture.md:36` and `CLAUDE.md:155`. `README.md:23` documents `--rank`. |
| 8 | Guardrails and hygiene | pass. Ruff clean inside verify, no new dependency, no secrets or user data. |
| 9 | Repository-specific footguns | pass (the list is empty) |
| 10 | Architecture | pass. No `src/` change since round 1; round 1's judgement stands, including its "Worth a look" about principle 5: `recommend_popular`'s own `seen` set, which the plan sanctioned. |

## Type check
```
> movie-recommender@0.0.0 check:intent
> node scripts/check-intent.mjs

type-check: FAIL (intent 6, feature)
  error: A live check is owed and not recorded. Do the steps in intents/6-ranking-evaluation/review.md → ## Live check, then set live_checked: <date> in intents/6-ranking-evaluation/metadata.yml.
  note:  16 file(s), 1174 line(s) changed outside intents/.
```
The only error is the owed live check, which is the owner's to clear.

## Findings
None needs rework or a decision.
- Worth a look (nit): `notes/results.md:63` says "slightly flattered". The disclosure is present and accurate: both models early-stop on the validation period that the table scores, MSE on validation RMSE and BPR on validation BPR loss, and popularity has no selection. It quotes no number. "Slightly" is an unmeasured judgement, though, and nobody measured the size of the effect; you could drop "slightly" if you want the sentence to claim only what was shown.
- Worth a look: R20 and R21 (`ranking.py:98`, the all-rated guard removed or weakened) still hang rather than fail (`tests/test_ranking.py` alone hangs past 40 s under each mutant). That is still a kill, because the suite never goes green, but a weak one. The fix would need `pytest-timeout` (a new dependency that needs a plan line) or a subprocess wrapper; neither is cheap enough to demand, so this stays a documented weak kill.

## Mutants
The round-2 harness ran the full `pytest -q` (no `-x`) per mutant with `MOVIELENS_DIR` unset; it asserted each edited file changed (`git diff --quiet` non-zero), recorded the FAILED test names and restored every file from a byte backup. Every round-1 pattern still matched exactly once.
- **Round-1 targets, all killed without data:** T10, T16, T17, T19, T33 and T34 (`train.py:189,207,206,214,186`) by `test_train.py::test_bpr_loader_and_optimiser_are_built_as_specified_and_step_once_per_batch`; T11 and T29 (`train.py:188,237`) by `test_bpr_negatives_see_every_train_rating_and_pair_count_is_positives_only`; T12 (`train.py:194`) by `test_bpr_first_validation_loss_uses_the_seeded_model_and_seeded_negatives`; R06 (`ranking.py:52`) by `test_top_k_masked_rejects_mismatched_shapes` and `test_top_k_masked_rejects_seen_with_fewer_rows_than_scores`; R13 (`ranking.py:72`) by `test_recommend_by_scores_rejects_misaligned_rows_and_bad_k`; R23 and R24 (`ranking.py:100,103`) by `test_sample_negatives_never_returns_a_rated_item_and_hits_both_free_ones`; E03 (`explore.py:114`) by `test_explore.py::test_model_recommendations_return_k_items_per_user`; E09 (`explore.py:127`) by `test_rank_gets_the_popularity_inputs_of_the_baseline`; X06 (`metrics.py:151`) by `test_metrics.py::test_render_ranking_markdown_exact`; and E08 (popularity `K` → `K - 1`, `explore.py:127`), added this round, by the new spy test and the two fixture-block tests.
- **Test-weakening checks** (each weakened test paired with its mutant; all SURVIVE, so each new assertion is load-bearing): loader seed assert → `generator is not None` with T10; AdamW assert → `len(optimisers) == 1` with T33 and with T34; shuffle assert → `"shuffle" in kwargs` with T16; zero_grad/step count → `calls["step"] >= 1` with T19; batch-size assert loosened with T17 (still killed by the call-count assert, a second independent kill; loosening both survives); the `rated` spy loosened to a subset check with T11 (still killed by `assert received[0][0, 15]`; loosening both survives); `n_train_pairs` assert → `> 0` with T29; draw band 45–55% → 0–100% with R23 and with R24; explore spy `(k, n_items)` → truthy with E09 (E08 is still killed by the fixture-block tests); `len(items) == 10` → `> 0` with E03; `match="scores must be"` → `match=""` with R13; the `Recall@5` header assert → `startswith("| Model | Recall@")` with X06; all three `match="do not agree"` → `match=""` with R06 (still killed: the row-count case then raises `IndexError`, not `ValueError`, so that case kills R06 whatever the message); the first-validation-loss test is sensitive to both seeds (`default_rng(5)` → `(6)` and `torch.manual_seed(5)` → `(6)` each make it fail on unmutated code).
- **Equivalent, unchanged since round 1:** R19 (`ranking.py` early `if len(users) == 0: return` removed), E01 (`explore.py` `model.eval()` removed in `model_recommendations`), E02 (`no_grad` → `.detach()`), E03b (`dataset.n_users + 1` to `recommend_by_scores`, `explore.py:114`). R20 and R21 hang (above).
- **Surviving mutants: none,** other than those four equivalents. No rework is expected to kill any mutant.

## Round-1 findings: resolution
- HIGH (`train.py`/`ranking.py` lines unproven without data): **resolved** (T10, T11, T12, T16, T17, T19, T33, T34, R23, R24 each killed without data by the tests named above).
- MEDIUM `explore.py:114,127` (E03/E09): **resolved** by `test_model_recommendations_return_k_items_per_user` and `test_rank_gets_the_popularity_inputs_of_the_baseline`; `_rank_expected` still uses `model_recommendations`, but the new K test makes that safe.
- MEDIUM `train.py:237` (T29): **resolved** (the fixture adds a rating of 2; the test asserts `n_train_pairs == len(train) - 1`).
- MEDIUM `notes/results.md:63`, needs decision: **resolved** per the owner's option (a): "both models choose their epoch by early stopping on the same validation period that this table scores, while popularity has no such selection…" is present, accurate, and quotes no number.
- MEDIUM `ranking.py:52,72` (R06/R13): **resolved** (direct `top_k_masked` tests match "do not agree", a row-count case, and `match="scores must be"` covers two cases).
- LOW `metrics.py:151` (X06): **resolved** by the `k=5` header assertion (`tests/test_metrics.py:318-319`). LOW AC13: **resolved** (`tests/test_rank_real.py` lines 90-94 compare all five metrics and `n_users` with the baseline row; passes on real data). LOW `notes/results.md:61` RMSE numbers: **resolved**. LOW `plan.md:263` 15 → 19: **resolved**. LOW `docs/architecture.md:23` `ranking` missing: **resolved** (`docs/architecture.md:24`).
- Worth a look (principle 5, plan-sanctioned): `recommend_popular` keeps its own per-user `seen` set beside `ranking.seen_matrix`: unchanged.

## Not checked
- R20 and R21 still kill only by hanging; there is no per-test timeout because adding one would be a new dependency.
- The `rank` block was not regenerated and the checkpoints were not diffed this round: `src/` is unchanged and `test_committed_block_equals_a_fresh_full_run` passed with data.
- The 80 round-1 mutants that were already killed were not re-mutated: production code is unchanged, and the rework only added test assertions without removing any.
- The size of the early-stopping advantage ("slightly flattered") is not measured.
- As in round 1: real-data determinism on other machines or torch versions, and whether 69 users can separate popularity from MF (BPR).

## Live check
- owed: rule 1. The diff touches `src/movie_recommender/train.py` and `src/movie_recommender/explore.py` (a `main()` entry point).
- steps: in the main checkout after the merge, or in the worktree with `MOVIELENS_DIR=C:/Users/eric/src/movie-recommender/data/ml-100k`:
  1. Run `uv run python -m movie_recommender.explore --rank` (about 25 s on CPU).
  2. Compare the printed table with the `<!-- rank:begin -->` block in `notes/results.md`.
  3. Run it a second time.
  4. Run `git status --short` and `git check-ignore -v checkpoints/mf.pt checkpoints/mf_bpr.pt`.
  5. Read the "What the ranking comparison says" section against the table, including the new early-stopping caution.
- you should see: three rows over the same 69 users, then "Users dropped (not in train): 116" (popularity 0.0961 / 0.1117 / 0.0434 / 0.8271 / 1.0000, equal to the §4 baseline row; MF (MSE) 0.0467 / 0.0584 / 0.0999 / 0.7988 / 0.5884; MF (BPR) 0.0874 / 0.1187 / 0.1243 / 0.7934 / 0.8391); identical output on the second run; both checkpoints present, ignored by `.gitignore:12` and not in `git status`; prose whose winner on each metric matches the table: popularity on Recall@10 and Diversity, MF (BPR) on NDCG@10 and Coverage, MF (MSE) with the lowest Popularity share.

## Verified myself vs. taken on trust
**Verified by the reviewer** at `7ca6bff` (own worktree; no remote; nothing pushed; `main` untouched by the branch): `npm run verify` exit 0 (`270 passed, 19 skipped`); `npm run check:intent` FAIL with only the owed live check; `sdlc:scan` `sampled: no`; with `MOVIELENS_DIR` (read-only) `uv run pytest -q` `289 passed` (the strengthened AC13 row check and the golden-block test included); `git diff acbcda8..HEAD -- src/` empty; every rework diff line read and every number in the notes prose checked against the block; 41 mutant and test-weakening runs plus the R20/R21 hang check; the real-data run regenerated the gitignored `checkpoints/mf.pt` and `checkpoints/mf_bpr.pt`.

**Coordinator, re-run** (worktree at `7ca6bff`, `git status --short` clean after):
- `npm run verify`: kit tests, ruff clean, `270 passed, 19 skipped`: matches the reviewer and the implementer.
- `npm run check:intent`: FAIL only for the owed live check: matches.
- `git diff acbcda8..HEAD --stat -- src`: empty: matches.
- R06, R13, R23, R24, T10, T11, T12, T16, T17, T19, T29, T33, T34, E03, E09, X06 (the round-1 harness): each killed without `MOVIELENS_DIR` (`1 failed`): match.

**Taken on trust:** that the tests were written test-first (the implementer's statement; it reports it wrote `train_bpr` first); that the round-1 findings outside this round's scope (B1–B12 at their implementing lines) still hold, because `src/` is unchanged.

# Round 1 (history)


- verdict: rework
- tier: reviewed
- reviewed-commit: acbcda896c55c3fa19d2851fba39be5d3a200c01
- round: 1
- sampled: no
- run: auto
- live-check: owed

Tier set by input 1, the path table: `src/movie_recommender/train.py` is a
Reviewed path by meaning (it loads checkpoints with `torch.load`).
`review_tier:` is empty. The HIGH finding below would also escalate it.
`npm run sdlc:scan -- --sample-due auto --exclude 6`: `sampled: no` (and the
verdict is not attest). `konmari: skip` is the owner's choice, not a finding.

### Passes
| # | Pass | Result |
| --- | --- | --- |
| 1 | Intent and plan match | pass. The diff covers subtasks 1–7 and nothing else. `train._warm_rows` moved to `ranking.warm_rows` with identical code; `train_mf` uses it and `tests/test_train.py` has only additions. `plan.md` above the Progress marker is byte-identical to `main`. The only change in `0056f42` to `explore.py` is a ruff reformat of the `rank_block` signature. |
| 2 | Type check | pass |
| 3 | Behaviour against the spec | findings (1): B1–B12 are met in the code at the line that implements each (see the list below); B13 has one deviation (the finding on `notes/results.md:61`). |
| 4 | Tests prove the behaviour | findings (5) |
| 5 | Conventions | pass |
| 6 | Numbers in prose | findings (2) |
| 7 | Documentation | findings (1) |
| 8 | Guardrails and hygiene | pass |
| 9 | Repository-specific footguns | pass (the list is empty) |
| 10 | Architecture | pass. `ranking` is pure and registered in `LAYERS["pure"]`, in the docs `Modules (layer pure)` line and in the `CLAUDE.md` map (principle 12); it imports only `split` (pure); no new dependency. One note under Findings, "Worth a look". |

Pass 3 detail, checked at the implementing line: seen = any train row, including a rating of 1; validation-only items stay rankable; candidates are warm items for every recommender; ties go to the lower index; short and empty rows are handled; `RELEVANT_MIN_RATING` is imported from `split`; `-F.logsigmoid(pos-neg).mean()`; negatives use `default_rng(seed+epoch)`; validation negatives are drawn once with `default_rng(seed)` before the loop; validation uses warm positives only; strict improvement, patience, a checkpoint on each improvement; the default path is `checkpoint_dir() / "mf_bpr.pt"`; `--rank` is in the mutually exclusive group; `load_model` is called after `train_mf`/`train_bpr`; the test period is never read.

### Type check
```
> movie-recommender@0.0.0 check:intent
> node scripts/check-intent.mjs

type-check: PASS (intent 6, feature)
  note:  16 file(s), 1042 line(s) changed outside intents/.
```

### Findings
- **HIGH** `src/movie_recommender/train.py:188,189,194,206,207,214,237` and `ranking.py:100,103`: without data, `npm run verify` does not prove several spec'd lines of `train_bpr` and `sample_negatives`, and in a spawned worktree that is the only suite that runs. Mutants that survive without data: **T10** loader generator `manual_seed(config.seed)` → `config.seed + 1` (B9.1); **T11** `rated = seen_matrix(train[train["rating"] >= 4], …)`, which lets low-rated items become negatives (B7/B9, I2: the `two_groups` fixture has only 5s, and the spy in `test_bpr_negatives_are_redrawn_every_epoch_and_never_rated` checks against the `rated` it was given, so it proves nothing); **T12** validation negatives `default_rng(config.seed)` → `seed + 100` (B9.4); **T16** `shuffle=False`; **T17** `batch_size=len(users)`; **T19** `optimizer.zero_grad()` deleted (gradients accumulate and no test notices); **T33** `lr=config.lr * 2`; **T34** `weight_decay=0.5`; **R23** first draw `rng.integers(0, n_items - 1, …)` and **R24** the redraw `rng.integers(0, n_items - 1, …)` (both make the draw non-uniform, against B7's "drawn uniformly"). With data all ten are killed, but only by `test_rank_real.py::test_committed_block_equals_a_fresh_full_run`: a golden-output change detector, not a proof of the line. **Needs rework:**
  - (a) mirror §5's `test_loader_and_optimiser_are_built_as_specified` for `train_bpr`: assert the loader kwargs `shuffle=True`, `batch_size == config.batch_size`, `generator.initial_seed() == config.seed`, and the AdamW `lr`/`weight_decay` (kills T10, T16, T17, T33, T34);
  - (b) add a train row rated 1–3 on an otherwise-free item and assert, through a spy on `sample_negatives`, that the `rated` it receives equals `seen_matrix(train, …)`, or that the item is never drawn (kills T11);
  - (c) with `lr=0.0`, `max_epochs=1`, assert `val_loss[0] == bpr_loss` on the warm positives with negatives from `sample_negatives(…, default_rng(seed))` on the seeded model, the way `test_first_epoch_loss_…` does for training (kills T12);
  - (d) spy on `optimizer.zero_grad`/`step` and assert one `zero_grad` per batch, or compare the weights after two batches with a hand loop (kills T19);
  - (e) in `test_sample_negatives_never_returns_a_rated_item_and_hits_both_free_ones` (`tests/test_ranking.py:141`), assert that items 6 and 7 each take 45–55% of the 2000 draws (under R23 item 7 gets about 43%, under R24 about 12.5%).
- **MEDIUM** `src/movie_recommender/explore.py:114,127`: without data, `model_recommendations`' `K` survives: **E03** `… dataset.n_items, K)` → `5)`. The `rank_data` fixture builds its expected block with `explore.model_recommendations` itself (`tests/test_explore.py` `_rank_expected`), so a mutation there changes the expected and actual blocks alike. With data it is killed by `test_no_train_item_is_recommended_and_every_item_is_warm`. The catalogue size passed to `recommend_popular` (**E09**, `dataset.n_items` → `n_items - 1`) survives in both modes: neither the fixture nor the real data ever reaches the unrated tail of the list, so the mutant only bites when a user's list reaches items with no train rating. **Needs rework:** build `_rank_expected`'s MF rows from `recommend_by_scores(…, k=10)` / `score_items` directly, not from `model_recommendations` (or add a no-data test that every list it returns has `K` items); and add a spy on `explore_module.recommend_popular` in a no-data `--rank` test that asserts it receives `(split.train, val.users, 10, dataset.n_items)`.
- **MEDIUM** `src/movie_recommender/train.py:237`: `n_train_pairs=len(users)` → `len(train)` (**T29**) survives in both modes: every BPR test fixture (`two_groups`, `random_positives`) has only ratings of 4 or 5, so positive pairs equal train rows. **Needs rework:** assert `n_train_pairs` on a fixture that has some ratings below 4.
- **MEDIUM** `notes/results.md:63`: "Nothing was tuned: both models use the default settings, the train period is the only data they learn from" does not say that both models choose their epoch by early stopping on the same validation period this table scores; popularity gets no such selection. `rank_block`'s docstring says it, the notes do not. **Needs decision:** add a sentence disclosing that epoch selection uses validation (the reviewer's recommendation), or keep the wording as within the spec's "nothing was tuned" (B13).
- **MEDIUM** `src/movie_recommender/ranking.py:52,72`: the two shape guards each survive removal in both modes (**R06**, **R13**). `test_recommend_by_scores_rejects_misaligned_rows_and_bad_k` (`tests/test_ranking.py:114`) still passes without the `recommend_by_scores` guard, because `zip(..., strict=True)` or `top_k_masked`'s guard raises a different `ValueError`. **Needs rework:** a direct `top_k_masked` test with mismatched `seen`/`candidate` shapes, and `match="scores must be"` on the `recommend_by_scores` case.
- **LOW** `src/movie_recommender/metrics.py:151`: a header with `Recall@10`/`NDCG@10` hard-coded instead of `{k}` (**X06**) survives in both modes, because `test_render_ranking_markdown_exact` (`tests/test_metrics.py:290`) passes only `k=10`. **Needs rework:** pass another `k` (for example 5) and expect `Recall@5 | NDCG@5`.
- **LOW** `tests/test_rank_real.py:90-91` (AC13): "the popularity row equals §4's baseline row" is checked only on Recall, NDCG and Coverage, plus `popularity ≈ 1.0`; Diversity (0.8271) and Users evaluated (69) are not compared with the committed baseline block. Progress calls this the "first four columns", but it is the name and three metrics. **Needs rework:** compare all five metrics and the user count with the baseline row (`| popularity | … | {pop.diversity:.4f} | {pop.popularity:.4f} | {pop.n_users} |`).
- **LOW** `notes/results.md:61`: B13 says the hand-written section quotes "only numbers present in the block", but it quotes "validation RMSE 0.9722 against 1.0751". Those numbers are in the `mf` block, not the `rank` block. **Needs rework:** drop the numbers from that parenthesis (for example "which this model does, see the RMSE above").
- **LOW** `intents/6-ranking-evaluation/plan.md:263`: Progress says "263 passed, 15 skipped without data"; `npm run verify` gives 263 passed, **19** skipped (282 with data is correct). **Needs rework:** 15 → 19.
- **LOW** `docs/architecture.md:23`: principle 1's list of the pure core (`split`, `metrics`, `baseline`, `rerank`, `model`, `stats`) leaves out `ranking`; the `Modules (layer pure)` line and `CLAUDE.md` were updated. **Needs rework:** add `ranking` to the principle 1 list.
- Worth a look (principle 5, plan-sanctioned): `baseline.recommend_popular` keeps its own per-user `seen` set beside `ranking.seen_matrix`, so the I2 masking rule has two homes; the plan allowed leaving it and Progress records that it was left. `split.evaluation_set` also still restates the cold rule that `ranking.warm_rows` now holds; its docstring scopes itself to "for training", which is accurate.

### Mutants (96, one per changed behavioural line; full pytest each; file change asserted with `git diff --quiet`; restored from a byte backup)
- Without data: 79 killed (R20 and R21 only by timeout: they hang the suite in an infinite rejection loop until the harness's 300 s limit, a weak kill since the suite has no per-test timeout), 13 survived; one of the 13 (R19) is equivalent.
- **Survivors without data (must be killed by the rework):** `ranking.py:52` R06; `ranking.py:72` R13; `ranking.py:100` R23; `ranking.py:103` R24; `train.py:189` T10; `train.py:188` T11; `train.py:194` T12; `train.py:207` T16; `train.py:206` T17; `train.py:214` T19; `train.py:237` T29; `train.py:186` T33 (lr) and T34 (weight_decay); `explore.py:114` E03; `explore.py:127` E09; `metrics.py:151` X06.
- With data, the survivors were re-run: R23, R24, T10, T11, T12, T16, T17, T19, T33, T34 and E03 are killed, all but E03 only by the golden-block test; still surviving with data: R06, R13, T29, E09, X06 (plus equivalents R19, E01, E02, E03b).
- **Equivalent, not counted:** R19 (empty-input early return removed: the same empty int64 array comes out); E01 (`model.eval()` removed in `model_recommendations`: `load_model` already returns `eval()` and there is no dropout); E02 (`no_grad` replaced by `.detach()`: identical numbers); E03b (`n_users + 1` to `seen_matrix`: the extra row is unused); the BPR global mean cancels in `pos - neg` and was not mutated.
- The validation-negatives-redrawn-every-epoch mutants (T13 at epochs ≥ 1 with a new seed, T13b from epoch 2 on) are killed without data by `test_bpr_validation_uses_warm_positives_only_with_fixed_negatives`.
- **Mutants the rework should kill, without `MOVIELENS_DIR`:** T10, T11, T12, T16, T17, T19, T33, T34, R23, R24, E03, E09, T29, R06, R13, X06.

### Not checked
- R20 and R21 hang rather than fail; a per-test timeout would turn that into a real kill, but none is configured.
- I did not mutate `tests/architecture_check.py`'s layer table or the docs lines; the real-tree architecture test passed.
- Real-data numbers on other machines or other torch versions: determinism was checked on this machine only.
- Model quality beyond the five metrics, and whether 69 users can separate popularity from MF (BPR) (the notes call it noise).

### Live check
- owed: rule 1. The diff touches `src/movie_recommender/train.py` and `src/movie_recommender/explore.py` (a `main()` entry point).
- steps: in the main checkout after merge (or in the worktree with `MOVIELENS_DIR=C:/Users/eric/src/movie-recommender/data/ml-100k`):
  1. Run `uv run python -m movie_recommender.explore --rank` (about 25 s on CPU).
  2. Compare the printed table with the `<!-- rank:begin -->` block in `notes/results.md`.
  3. Run it a second time.
  4. Run `git status --short` and `git check-ignore -v checkpoints/mf.pt checkpoints/mf_bpr.pt`.
  5. Read the "What the ranking comparison says" section against the table.
- you should see: three rows over the same 69 users, with "Users dropped (not in train): 116" (popularity 0.0961 / 0.1117 / 0.0434 / 0.8271 / 1.0000, equal to the §4 baseline row; MF (MSE) 0.0467 / 0.0584 / 0.0999 / 0.7988 / 0.5884; MF (BPR) 0.0874 / 0.1187 / 0.1243 / 0.7934 / 0.8391); identical output on the second run; both checkpoints present, ignored by `.gitignore:12` and not in `git status`; a prose section whose winner on each metric matches the table: popularity on Recall@10 and Diversity, MF (BPR) on NDCG@10 and Coverage, MF (MSE) with the lowest Popularity share.

### Verified myself vs. taken on trust
**Verified by the reviewer** at `acbcda8` (own worktree; no remote): `npm run verify` exit 0 (pytest `263 passed, 19 skipped`); `npm run check:intent` PASS; `sdlc:scan` `sampled: no`; with `MOVIELENS_DIR` (read-only) `uv run pytest -q` `282 passed`; `explore --rank` twice on the real data: byte-identical (`cmp`), about 23 s each, identical to the committed block; `--rank --write` into a scratch copy of `notes/results.md` came out byte-identical to the committed file; every hand-written claim checked against the block (the order on all five metrics, "lower Popularity share is less popularity-driven", the 69/116 counts, the noise caveat): all correct except the two findings on `notes/results.md`; 96 mutants as above. Side effects: the reviewer's real-data runs regenerated `checkpoints/mf.pt` and `checkpoints/mf_bpr.pt` (gitignored), and the E21 mutant overwrote `checkpoints/mf_bpr.pt` with a tiny-fixture model; the live check rewrites both files.

**Coordinator, re-run** (worktree at `acbcda8`, `git status --short` clean after):
- `npm run verify`: kit tests, ruff clean, `263 passed, 19 skipped`: matches the reviewer and the implementer.
- `npm run check:intent`: PASS: matches.
- R06, R13, R23, R24, T10, T11, T12, T16, T17, T19, T29, T33, T34, E03, E09, X06 (the reviewer's own mutant definitions, applied by its harness): each survives without `MOVIELENS_DIR` (`263 passed, 19 skipped`): match. T13 (validation negatives redrawn every epoch): killed (`1 failed`): matches.

**Taken on trust:** that the MSE model in `--rank` equals the `--train` one (same config and seed; the two checkpoints were not diffed); the implementer's statement that the tests came first (it reports it wrote `train_bpr` before its tests).

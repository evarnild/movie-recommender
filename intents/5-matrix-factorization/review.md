<!-- generated-by: movie-recommender/review@0.3.0 -->
# §5 review — Step 4: matrix factorisation in PyTorch

verdict: escalate
tier: reviewed
reviewed-commit: 9ed89b3fa13b3d7062e092eb12748e5bfc70ba2e
round: 2
sampled: no
run: auto
live-check: owed

The tier comes from the path table, "by meaning": `src/movie_recommender/train.py`
loads checkpoints with `torch.load`. The diff also changes the enforcement of
principles 1 and 2 (`tests/architecture_check.py`). `metadata.yml` has no
`review_tier`, and nothing lowers the tier. `npm run sdlc:scan -- --sample-due
auto --exclude 5`: `sampled: no`. `konmari: skip` is the owner's choice, not a
finding. `status: in-review` is set. No finding needs rework, so the verdict at
the Reviewed tier is `escalate`: the owner reads the diff.

This round reviews the rework `3007e08..9ed89b3`: `dd339da` and `4ba5ee5`, plus
metadata-only commits. `train.py`, `model.py`, `explore.py` and `config.py` are
unchanged since round 1. The only source change is one comment line in
`stats.py`.

## Passes
| # | Pass | Result |
| --- | --- | --- |
| 1 | Intent and plan match | pass. The rework touches only what the round-1 findings name: `CLAUDE.md`, `notes/results.md`, the `stats.py` comment, `tests/architecture_check.py`, and `tests/test_{architecture,explore,model,train}.py`. Its Progress entry is in `plan.md`. Nothing outside the findings changed; `_warm_rows` and the `mf` block were left untouched. |
| 2 | Type check | pass. The only error is the owed live check, which is the owner's to clear. |
| 3 | Behaviour against the spec | pass. AC17 is now met: `explore` importing a module missing from the layer table is rejected, in absolute and relative form. The B12 paragraph quotes only numbers in the block. The B10 departure now has its comment. |
| 4 | Tests prove the behaviour | pass. 71 original mutants (A8 retired, because the rework changed its target line) plus 3 new checker mutants and 17 test-weakening mutants. Every non-equivalent source mutant is killed without data. |
| 5 | Conventions (`CLAUDE.md`) | pass. The new tests fake everything (spies on `DataLoader`/`AdamW`, a spy for `train_mf`, synthetic fixtures); no real data; the defaults test never writes a checkpoint. |
| 6 | Numbers in prose | pass. The paragraph's numbers (0.9722, 1.0751, 9.6%, 1.1643, 0.4375, epoch 3 of 6, 1,516) are all in the `mf` block, and "patience 3" is gone. The Progress entry's "221 passed, 15 skipped" reproduces. The block still equals a fresh full run: AC15 passes with data. |
| 7 | Documentation | pass. `CLAUDE.md` item 1 names `checkpoint_dir()` (`<repo>/checkpoints`, gitignored; mutant C1 confirms the path); item 2 says `stats` renders "the matrix-factorisation table"; item 4 says `explore` is the entry layer's "only member" (B15). |
| 8 | Guardrails and hygiene | pass. Ruff green inside `npm run verify`; no dependency added; no secret or data committed; no text reaches a shell, eval, SQL or HTML. |
| 9 | Repository-specific footguns | pass (the list is empty) |
| 10 | Architecture | pass. Principle 11: the comment is at `stats.py:115`, above the docstring, which stays intact (`render_mf_markdown.__doc__` checked). Principle 5: `_warm_rows` still restates `split.evaluation_set`'s cold rule; the plan sanctions it, so it is carried over as "Worth a look". |

## Type check
```
> movie-recommender@0.0.0 check:intent
> node scripts/check-intent.mjs

type-check: FAIL (intent 5, feature)
  error: A live check is owed and not recorded. Do the steps in intents/5-matrix-factorization/review.md → ## Live check, then set live_checked: <date> in intents/5-matrix-factorization/metadata.yml.
  note:  17 file(s), 973 line(s) changed outside intents/.
```
exit 1. The only error is the owed live check, which the owner clears (policy exception), not rework.

## Findings
- **LOW** `tests/architecture_check.py:83-84`: the new unknown-target rule also fires on a name imported from the package root. For example `check_source("explore", "from movie_recommender import main\n")` reports `main (not in the layer table)`, because `__init__.py` defines `main()`. Nothing in the tree imports it today, so `test_real_tree_is_compliant` stays green. This follows AC17's wording, and the checker cannot tell a module from a package attribute. Worth a look: if someone imports from `movie_recommender/__init__` later, they will need to add it to the table or exempt it.
- **LOW** `src/movie_recommender/train.py:98-101` (`_warm_rows`): carried over from round 1, unchanged. It duplicates `split.evaluation_set`'s cold rule (principle 5). The plan sanctions it and AC14 pins the two counts together. Worth a look for §6.
- Nit, not a finding: `CLAUDE.md:153` was edited in place and is now a 107-character line, against about 75 elsewhere in the list.

## Mutants (no `MOVIELENS_DIR`, full `uv run pytest -q` each)
Byte-level replace; each edited file checked with `git diff --quiet` before the run; restored from a backup copy.
- **Round-1 targets, all KILLED, with the killing test:** A6 (`tests/architecture_check.py:24`, add `"entry"` to `ALLOWED_PROJECT["entry"]`): `test_violations_are_caught[explore-from movie_recommender import explore\n]`; T9 (`train.py:81`, `if len(train) == 0:` → `if False:`): `test_empty_train_raises`; T13 (`weight_decay=0.0`), T14 (`AdamW` → `Adam`), T16 (`shuffle=False`), T17 (generator removed), T18 (generator `manual_seed(0)`): `test_loader_and_optimiser_are_built_as_specified`; T24 (`train.py:122`, `torch.sqrt` removed): `test_val_rmse_is_the_root_of_the_mean_squared_error`; E2 (`explore.py:132`, `"mf.pt"` → `"model.pt"`) and E3 (`TrainConfig()` → `TrainConfig(max_epochs=1)`): `test_train_defaults_are_the_default_config_and_checkpoint_path`; E6 (`explore.py:40`, `mf:begin` → `mf:start`): `test_mf_markers_are_the_documented_ones`; M2b (`model.py:17`, `item_emb` `std=0.2`): `test_widths_and_init`; **AC17** (`tests/architecture_check.py:83-84`, the unknown-target branch replaced by `pass`, the old skip): both `mystery` cases of `test_violations_are_caught`.
- The rest of round 1's list, re-run, all KILLED: A1–A5, A7, A9, A10, D1, M1–M10, C1, T1–T8, T10–T12, T15, T19–T23, T25–T37, ST1–ST4, E1, E4, E5, E7; and a new A8n (`elif … and layer != "io"`).
- Tautology checks on the new tests (each weakens one assertion and also applies the source mutant it should catch; all SURVIVE, which shows each new assertion is the only thing catching its mutant): X1 generator seed `== 7` → `>= 0` with T18; X2 `optimisers == [...]` → `len(optimisers) <= 1` with T13 and T14; X3 `shuffle is True` → `True` with T16, and the generator assertion dropped with T17; X4 both `val_rmse` assertions → `> 0` with T24; X5 `seen["config"] == TrainConfig()` → `is not None` with E3, and `seen["path"] == …` → `is not None` with E2; X6 the two `mystery` cases removed with AC17, and the `explore→explore` case removed with A6; X7 the `MF_BEGIN` assertion removed with E6; X8 the `item_emb` std assertion removed with M2b; X9 match `"train has no rows"` → `"train"` with T9. Further checks, KILLED: X4_mse_only (the `val_rmse` test compares against the MSE: it fails on correct code, so it tells RMSE from MSE), X7_end (`MF_END` → `mf:stop`), X8_mean (`item_emb` `mean=0.1`).
- **SURVIVED, both equivalent, no action:** M11 (`model.py:29`, `self.user_bias(users).squeeze(1)` → `.squeeze()`: broadcasting gives the same `(B,)`); AC17u (`tests/architecture_check.py:83`, `if target_layer is None:` → `if target_layer is None and module != "explore":`: an unknown target falls through to the `elif`, where `None not in ALLOWED_PROJECT[layer]`, so a violation is still reported; only the message text differs).

## Checker probes (AC17 / B14)
- The real tree passes (`test_real_tree_is_compliant` green; every project import in `src/` grepped).
- Rejected: `from .mystery import x`, `from movie_recommender import mystery`, `from movie_recommender import explore`, `from . import explore`, `import movie_recommender.explore` (all from `explore`).
- Accepted (no false positive): `from movie_recommender import data`, `from movie_recommender import data, train, config`, `from . import metrics, stats`, `import movie_recommender`, `import movie_recommender.data`, and `from movie_recommender.split import EvalSet` (from `metrics`).

## Round-1 findings: resolution
- HIGH AC17 unknown target: **resolved** (`tests/architecture_check.py` lines 83-84 report a target not in the table; `mystery` and `.mystery` added to `test_violations_are_caught`).
- HIGH `--train` defaults (E2, E3): **resolved** (`test_train_defaults_are_the_default_config_and_checkpoint_path`, `tests/test_explore.py:339`).
- HIGH empty-train guard (T9): **resolved** (`match="train has no rows"`, `tests/test_train.py:268`; the guard is at `train.py:81`).
- HIGH validation metric (T24): **resolved** (`test_val_rmse_is_the_root_of_the_mean_squared_error`, `tests/test_train.py:285`; `lr=0.0`, `max_epochs=1`, a reseeded model recomputed in the test, plus a guard that RMSE ≠ MSE).
- HIGH optimiser and loader (T13, T14, T16, T17, T18): **resolved** (`test_loader_and_optimiser_are_built_as_specified`, `tests/test_train.py:297`; `seed=7`, `weight_decay=0.03`, also `num_workers == 0` and `batch_size`).
- MEDIUM item-embedding init (M2b): **resolved**. MEDIUM entry → entry (A6): **resolved**.
- LOW "patience 3" in `notes/results.md`: **resolved**. LOW `CLAUDE.md` map: **resolved**. LOW B10 comment (principle 11): **resolved**. LOW marker literal (E6): **resolved**. LOW `_warm_rows` duplication: **open, Worth a look** (unchanged, plan-sanctioned).

## Not checked
- Whether AC15 reproduces on another machine or torch build; it passes on this machine only.
- Per-mutant runs used `uv run pytest` (the whole Python suite), not `npm run verify`; the Node kit tests cannot observe Python behaviour, so survivors are not overstated.
- `python -m movie_recommender.explore --train` was not run by hand this round; the AC15 data test ran a full training run and matched the committed block.
- The checker's handling of package-root attributes (the first LOW) has only a probe, no test.
- Edge cases outside the spec, unchanged from round 1: a NaN validation loss on epoch 1 leaves `best_epoch = 0` with no checkpoint written.
- Runtime behaviour on real data: only the owner's live check counts.

## Live check
- owed: rule 1 of "Live checks". The diff touches `src/movie_recommender/train.py` (trains on real data, writes checkpoints) and adds a mode to `src/movie_recommender/explore.py`'s `main()`.
- steps: from the worktree `C:/Users/eric/src/movie-recommender-wt/5-matrix-factorization` (or the main checkout after the merge), with `MOVIELENS_DIR=C:/Users/eric/src/movie-recommender/data/ml-100k`:
  1. `uv run python -m movie_recommender.explore --train` and compare the printed table with the `<!-- mf:begin -->` block in `notes/results.md`.
  2. `ls checkpoints/mf.pt`, then `git status --short`, and confirm the checkpoint is not listed.
  3. Run step 1 again and check you get the same numbers.
  4. `uv run python -m movie_recommender.explore --train --write notes/results.md`, then `git diff notes/results.md`: the diff should be empty and the baseline block untouched.
- you should see: training rows 80,003; validation rows used 1,516; 6 epochs, best 3; training loss 1.1643 → 0.4375; validation RMSE 0.9722 against the global-mean 1.0751; improvement 9.6%. The run takes about 7 s. `checkpoints/mf.pt` exists and is not tracked, and a second run prints the same numbers.

## Verified myself vs. taken on trust
**Verified by the reviewer** at `9ed89b3` (existing worktree; nothing checked out, committed or pushed): `npm run verify` exit 0 (`221 passed, 15 skipped`); `npm run check:intent` FAIL with the owed live check as its only error; `sdlc:scan` `sampled: no`; with `MOVIELENS_DIR` (read-only) `uv run pytest -q` `236 passed` in 17 s, no skips, so `test_train_real.py` (AC15) ran; `git diff 3007e08..HEAD` read in full; all the mutants above through a harness reusing round 1's definitions (every pattern matched except A8, whose target line the rework replaced; AC17 and A8n stand in for it); the checker probes run directly; `git status --short` empty after every run.

**Coordinator, re-run** (worktree at `9ed89b3`, `git status --short` clean after):
- `npm run verify`: kit tests, ruff clean, `221 passed, 15 skipped`: matches the reviewer and the implementer.
- `npm run check:intent`: FAIL only for the owed live check: matches.
- A6, T9, T13, T14, T16, T17, T18, T24, E2, E3, E6, M2b and AC17: each killed without `MOVIELENS_DIR` (`1 failed, 220 passed, 15 skipped`; AC17: `2 failed`), by the tests the reviewer names: match.
- M11 and AC17u survive (equivalent): match. X4_mse_only killed; X1_seed, X5_cfg, X5_path and X9_t9 (a weakened assertion plus the source mutant it should catch) survive, confirming each new assertion is the only thing catching its mutant: match.

**Taken on trust:** that round 1's data-mode results for mutants not re-run with data still hold (moot: every target is now killed without data); that the earlier rounds of §3 and §4 still hold (the AC14 warm count relies on `evaluation_set`; its test passes).

# Round 1 (history)


- verdict: rework
- tier: reviewed
- reviewed-commit: 3007e08d9383344aaacfc880406a60d203246f2d
- round: 1
- sampled: no
- run: auto
- live-check: owed

The tier comes from the path table, "by meaning": `src/movie_recommender/train.py`
loads checkpoints with `torch.load`. The diff also changes the enforcement of
principles 1 and 2 (`tests/architecture_check.py`, `docs/architecture.md`), and
this round's HIGH findings would raise it to Reviewed on their own.
`metadata.yml` has no `review_tier`. `npm run sdlc:scan -- --sample-due auto
--exclude 5`: `sampled: no`. `konmari: skip` is the owner's choice, not a
finding.

### Passes
| # | Pass | Result |
| --- | --- | --- |
| 1 | Intent and plan match | pass. The diff covers subtasks 1–7 and nothing else. The entry layer is planned scope (spec I7). The implementer's header paragraph in `notes/results.md` stays within B12: its only number, 1,516, is in the block. |
| 2 | Type check | pass |
| 3 | Behaviour against the spec | findings (3): AC17 partly unmet; B12 paragraph quotes a number that is not in the block; B10 signature deviation (judged below) |
| 4 | Tests prove the behaviour | findings (5): 72 mutants; 52 killed without data; of the 20 that survived without data, 7 more are killed only by the `needs_data` AC15 test and 6 survive in both modes (list below) |
| 5 | Conventions (`CLAUDE.md`) | pass. Seeds are set in `train` only, `model` is pure, no live model or API calls, fixtures synthetic. |
| 6 | Numbers in prose | pass. Every number in the `mf` block, the paragraph, the Progress entry ("214 passed, 15 skipped" / "229 passed", "about 7 s", 9.6%) and the test comments (6.5/2.2/0.8/6.3/3.4, 2.33, batches 4/4/2) reproduces. |
| 7 | Documentation | findings (1): the `CLAUDE.md` map is slightly stale |
| 8 | Guardrails and hygiene | pass. Ruff green; `pyproject.toml` and `uv.lock` untouched; nothing secret committed; `checkpoints/` gitignored (`.gitignore:12`); no text reaches a shell, eval, SQL or HTML. |
| 9 | Repository-specific footguns | pass (the list is empty) |
| 10 | Architecture (`docs/architecture.md`) | findings (1, plus one "Worth a look"): principle 11 (the B10 departure has no code comment); principle 5 (warm-row rule duplicated, sanctioned by the plan) |

### Type check
```
> movie-recommender@0.0.0 check:intent
> node scripts/check-intent.mjs

type-check: PASS (intent 5, feature)
  note:  17 file(s), 892 line(s) changed outside intents/.
```
exit 0

### Findings
- **HIGH** `tests/architecture_check.py:82-84`: AC17 is not met. AC17 says the checker rejects "`explore` importing a module missing from the layer table". It does not: a target whose layer is `None` is skipped. `check_source("explore", "from movie_recommender import mystery\n")` returns `[]`, and so does `from .mystery import x`. No test covers it. (`main` behaved the same, so nothing regressed, but the spec asks for it.) The real tree imports only modules in the table, so tightening the check breaks nothing current. **Needs rework:** in `check_source`, add a violation for a project import target that is not in `LAYERS` (`f"{module} ({layer}) imports {target} (not in the layer table)"`), and add `("explore", "from movie_recommender import mystery\n")` to `test_violations_are_caught`. Expected kill: an AC17 mutant that restores the `target_layer is not None` skip.
- **HIGH** `src/movie_recommender/explore.py:132`: the defaults of `--train` are not proven in either mode. B9 sets the default checkpoint path `checkpoints/mf.pt` and B11 says `--train` "trains with the default `TrainConfig`". Every `main` test injects both values, and the AC15 data test calls `mf_block` directly. Mutant **E2** (`checkpoint_dir() / "mf.pt"` → `"model.pt"`) and mutant **E3** (`TrainConfig()` → `TrainConfig(max_epochs=1)`) survive, with and without data. **Needs rework:** add a test in `tests/test_explore.py` that monkeypatches `explore_module.train_mf` with a spy returning a fixed `TrainResult`, runs `main(["--train"])` on the `mf_data` fixture with no keyword arguments, and asserts that the spy got `TrainConfig()` and `checkpoint_dir() / "mf.pt"`.
- **HIGH** `src/movie_recommender/train.py:113-114`: the empty-train guard (B6.9, AC10) is not proven. Mutant **T9** (`if len(train) == 0:` → `if False:`) survives, with and without data, because `test_train.py:352` uses `match="train"` and the warm-row error ("validation has no rows with a user and an item seen in train") also contains "train". **Needs rework:** change the match at `tests/test_train.py:352` to `"train has no rows"`.
- **HIGH** `src/movie_recommender/train.py:154`: the validation metric is not proven by `npm run verify`. Mutant **T24** (drop `torch.sqrt`, so `val_rmse` becomes MSE) survives without data: every unit test compares `val_rmse` relatively (equal runs, below the baseline, min/argmin). Only the `needs_data` AC15 block test kills it. **Needs rework:** add a unit test with `lr=0.0, max_epochs=1` asserting that `val_rmse[0]` equals the RMSE of the freshly seeded model on the warm validation rows, recomputed in the test the way `seeded_model_mse` does it.
- **HIGH** `src/movie_recommender/train.py:122-131`: the optimiser and loader settings of B6.1 and B6.3 are proven only by the `needs_data` AC15 test, or not at all. Mutant **T18** (generator seeded with `0` instead of `config.seed`) survives with and without data (equivalent under the default seed 0; AC6's "different seed" check passes anyway because the initial weights differ). These survive without data and are killed only by AC15 with data: **T13** (`weight_decay=0.0`: every unit config has `weight_decay=0.0`), **T14** (`AdamW` → `Adam`), **T16** (`shuffle=False`), **T17** (generator removed). **Needs rework:** add a unit test that spies on `train_module.DataLoader` and on `torch.optim.AdamW` (via monkeypatch) and asserts `shuffle=True`, `num_workers=0`, `generator.initial_seed() == config.seed`, and `AdamW` built with `lr=config.lr, weight_decay=config.weight_decay`; use a config with `seed=7` and `weight_decay=0.03`.
- **MEDIUM** `src/movie_recommender/model.py:17`: the item-embedding initialisation of B1 is not proven without data. Mutant **M2b** (`std=0.1` → `std=0.2` on `item_emb`) survives; `test_model.py:76-77` checks only `user_emb`; it is killed with data (AC15). **Needs rework:** in `test_widths_and_init`, add the same std and mean assertions for `m.item_emb.weight`.
- **MEDIUM** `tests/architecture_check.py:24`: B13 ("the entry layer is imported by nothing") is not proven for entry → entry imports. Mutant **A6** (add `"entry"` to `ALLOWED_PROJECT["entry"]`) survives in both modes. **Needs rework:** add `("explore", "from movie_recommender import explore\n")` to `test_violations_are_caught`.
- **LOW** `notes/results.md:35`: the paragraph says "Early stopping with patience 3 chose epoch 3". The 3 in "patience 3" is a config value that is not in the block, and B12 says the paragraph quotes only numbers in the block. Every other number in it is in the block, and the paragraph makes no claim about ranking. **Needs rework:** drop "with patience 3" ("Early stopping chose epoch 3 and ended the run at epoch 6").
- **LOW** `CLAUDE.md:152-155`: the module map is slightly stale: `config` lists only `data_dir()` (`checkpoint_dir()` now lives there, B9); `stats` is described as "(dataset summary and its Markdown)" but now also renders the matrix-factorisation block; B15 asks the map to say that `explore` is the entry layer's only member and `CLAUDE.md` only implies it. **Needs rework:** add `checkpoint_dir()` (`<repo>/checkpoints`, gitignored) to item 1, add "and the matrix-factorisation table" to `stats`, and add "its only member" to item 4.
- **LOW** `src/movie_recommender/stats.py:114`: `render_mf_markdown(result)` takes no `config`, although spec B10 reads `render_mf_markdown(result, config)`. The reviewer's judgement: acceptable without a spec amendment, because none of the nine rows B10 lists comes from the config, so the parameter would be unused; the deviation is recorded in Progress and AC12 pins the exact block. Principle 11 still asks for a code comment where a deliberate departure is implemented, and there is none. **Needs rework:** add a one-line comment at `stats.py:114` ("B10 reads `(result, config)`; no config value appears in the block, so it takes the result only"). Amending B10's signature is the owner's option, not required.
- **LOW** `src/movie_recommender/explore.py:40`: the marker literal is not proven without data. Mutant **E6** (`mf:begin` → `mf:start`) survives without data, because the tests import `MF_BEGIN` rather than the text; it is killed with data (AC15 splits `notes/results.md` on it). **Needs rework:** assert `MF_BEGIN == "<!-- mf:begin -->"` and `MF_END == "<!-- mf:end -->"` in `test_explore.py`.
- **LOW** `src/movie_recommender/train.py:98-101`: `_warm_rows` restates the cold rule of `split.evaluation_set` (`split.py:93-95`), which is principle 5. The plan sanctions it ("`train` never imports `data` or `split`") and AC14 pins the two counts together. Worth a look: §6 may want one shared helper in the pure core.

#### The points the brief asked the reviewer to judge
1. **Entry layer.** Every current import passes (`test_real_tree_is_compliant` is green and every project import was grepped). Every old violation is still in the list except `explore → train`, which B13 makes legal. The replaced tests are equal or stronger: `explore → data` is still asserted as accepted; `explore → train`, `explore → metrics` and `explore → config` are added; `train`, `metrics`, `config` and `data → explore`, `train → data` and `coldstart → train` are rejected. Principle 2 wording, the four `Modules (layer …)` lines (the consistency test passes; mutant A1 killed) and the empty Recorded-exceptions table (new test; mutant D1 killed) all match B13 and B14. Gaps: the AC17 unknown-target case and entry → entry (findings above).
2. **`model.py`.** Formula, init N(0, 0.1²), zero biases and the `global_mean` buffer are correct. Dropping each of the four terms (M7–M10) is killed by the four-distinct-terms test; M5 (buffer → Parameter) is killed.
3. **`train_mf`.** Train-only mean (T12 killed); warm rows (T7, T8, T35 killed); `train()`/`eval()`/`no_grad` (T19–T21 killed); strict improvement (T25), patience (T27), checkpoint on improvement (T26), batch-size-weighted loss (T22) all killed. `stopped_early` is set only when the patience rule fires, including on the last allowed epoch, consistent with B6.6. `train_mf` returns only `TrainResult`; B6's lead sentence says exactly that ("returns a frozen `TrainResult` and leaves the best model on disk"), so the "model returned" in B6.7 and AC9 has no object; the checkpoint is proven to be the best epoch's (`test_checkpoint_is_the_best_epoch_not_the_last`, including the `max_epochs = best_epoch` re-run). Judged consistent.
4. **Checkpoint.** `weights_only=True` (T5 killed by the pickled `_Evil` test); the reload is exact (`torch.equal`), the keys exact (T4 killed), the loaded model in eval mode (T6 killed). Real data: the reload is identical (AC14 passes).
5. **Deviations.** See the B10 finding. The header paragraph is acceptable.
6. **The `mf` block on real data.** It reproduces exactly on the reviewer's machine, twice: 80,003 / 1,516 / 6 / 3 / 1.1643 / 0.4375 / 0.9722 / 1.0751 / 9.6%. The stdout differs from the committed block only by Windows CRLF; the `--write` path writes LF and is tested.
7. **`explore --train`.** Mutually exclusive with the other modes (E5 killed); the injection is keyword-only and has no CLI flag; `mf_block` never reads `split.test` (E1 killed by the spy test); the existing explore tests are unchanged in the diff (additions only).

#### Mutants (72 total)
- **Survived in both modes (without and with `MOVIELENS_DIR`):** A6 (`tests/architecture_check.py:24`, add `"entry"` to `ALLOWED_PROJECT["entry"]`); M11 (`model.py:29`, `.squeeze(1)` → `.squeeze()` on `user_bias`: **equivalent**, broadcasting gives the same `(B,)`, no action); T9 (`train.py:113`, `if len(train) == 0:` → `if False:`); T18 (`train.py:131`, `manual_seed(config.seed)` → `manual_seed(0)`); E2 (`explore.py:132`, `checkpoint_dir() / "mf.pt"` → `"model.pt"`); E3 (`explore.py:132`, `TrainConfig()` → `TrainConfig(max_epochs=1)`).
- **Survived without data only (killed by `test_train_real.py::test_committed_block_equals_a_fresh_full_run`):** M2b (`model.py:17`, `item_emb` `std=0.1` → `0.2`); T13 (`train.py:123`, `weight_decay=config.weight_decay` → `0.0`); T14 (`train.py:122`, `torch.optim.AdamW(` → `torch.optim.Adam(`); T16 (`train.py:129`, `shuffle=True` → `False`); T17 (`train.py:131`, generator removed); T24 (`train.py:154`, `torch.sqrt(...)` removed); E6 (`explore.py:40`, `<!-- mf:begin -->` → `<!-- mf:start -->`).
- **Killed without data:** architecture A1–A5, A7–A10, D1; model M1, M2 (item init removed), M3–M10; config C1; training T1–T8, T10–T12, T15, T19–T23, T25–T37; stats ST1–ST4; explore E1, E4, E5, E7.
- **Mutants the rework is expected to kill, without `MOVIELENS_DIR`:** A6, T9, T18, E2, E3, M2b, T13, T14, T16, T17, T24, E6, plus the new AC17 unknown-target case.

### Not checked
- Whether AC15 reproduces on another machine or torch build: it is exact on this one only, and the plan expects possible differences across machines.
- The per-mutant runs used `uv run pytest` (the whole Python suite), not the full `npm run verify`: the Node kit tests cannot observe Python behaviour, and ruff could only add kills, so survivors are not overstated.
- The tests themselves were not mutated; nor `docs/architecture.md` beyond the exceptions table (D1), nor the `test_train_real.py` fixtures.
- Edge cases outside the spec: a NaN validation loss on epoch 1 would leave `best_epoch = 0` with no checkpoint written. No test covers it and the spec does not ask for one.
- Real-data training runs in seconds and the reviewer ran it, but only the owner's live check counts as runtime evidence.

### Live check
- owed: rule 1 of "Live checks". The diff touches `src/movie_recommender/train.py` (trains on real data, writes checkpoints) and adds a mode to `src/movie_recommender/explore.py`'s `main()`.
- steps (from the main checkout after the rework, or from the worktree `C:/Users/eric/src/movie-recommender-wt/5-matrix-factorization` with `MOVIELENS_DIR=C:/Users/eric/src/movie-recommender/data/ml-100k`):
  1. `uv run python -m movie_recommender.explore --train` and compare the printed table with the `<!-- mf:begin -->` block in `notes/results.md`.
  2. `ls checkpoints/mf.pt`, then `git status --short` and confirm the checkpoint is not listed.
  3. Run step 1 again and see the same numbers.
  4. `uv run python -m movie_recommender.explore --train --write notes/results.md` then `git diff notes/results.md`, which should be empty (the baseline block is untouched).
- you should see: Training rows 80,003; validation rows used 1,516; 6 epochs, best 3; training loss 1.1643 → 0.4375; validation RMSE 0.9722 against the global-mean 1.0751; improvement 9.6%. The run takes about 7 s. `checkpoints/mf.pt` exists and is not tracked. A second run is identical.

### Verified myself vs. taken on trust
**Verified by the reviewer** at `3007e08` (own worktree; nothing checked out; no remote): `npm run verify` exit 0 (`214 passed, 15 skipped`); `npm run check:intent` PASS; `sdlc:scan` `sampled: no`; with `MOVIELENS_DIR` (read-only) `uv run pytest -q` `229 passed` in 16 s; `explore --train` twice on real data (6.7 s): identical outputs, equal to the committed block apart from CRLF; the checkpoint is gitignored; 72 mutants by byte-level replace, each guarded by `git diff --quiet` and restored from a backup copy, the 13 survivors re-run with data; checker probes run directly (unknown targets, entry → entry, `coldstart → data`); every changed file read in the diff. Side effects: the reviewer's runs and mutant E7 rewrote the worktree's gitignored `checkpoints/mf.pt`; no tracked file changed.

**Coordinator, re-run** (worktree at `3007e08`, `git status --short` clean after):
- `npm run verify`: kit tests, ruff clean, `214 passed, 15 skipped`: matches the reviewer and the implementer.
- `npm run check:intent`: PASS: matches.
- A6, T9, T18, E2, E3, M2b, T13, T14, T16, T17, T24, E6 (the reviewer's own mutant definitions, applied by its harness): each survives without `MOVIELENS_DIR` (`214 passed, 15 skipped`): match.

**Taken on trust:** the implementer's statement that the whole run takes "about 7 s" on its machine (the reviewer measured 6.7 s); that the earlier rounds of §3 and §4 still hold (the AC14 warm count relies on `evaluation_set`; its test passes).

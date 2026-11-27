<!-- generated-by: movie-recommender/build-plan@0.3.0 -->
# §5 plan — Step 4: matrix factorisation in PyTorch

Intent: [intent.md](intent.md) · Spec: [spec.md](spec.md)

Approved before any code exists. If the plan turns out wrong mid-execution,
stop, fix the plan, and re-approve — don't push through.

## Goal

Add the entry layer (B13–B15), the `MatrixFactorization` model (`model.py`),
the training loop with early stopping and checkpoints (`train.py`),
`config.checkpoint_dir()`, a Markdown summary of a run (`stats.py`), an
`explore --train` mode, and `notes/results.md`'s `mf` block with the real
validation RMSE against the global-mean baseline. This is every outcome bullet
of the intent and B1–B15 of the spec.

## Risks

- **§4 merged (re-read 2026-11-27 on `main` at `eff6cb3`).** The items below
  were re-read there as code, replacing the earlier citations from §4's spec
  and plan. `--train` joins the mutually exclusive mode group that `explore.main`
  already has (`--split`, `--baseline`) and needs its own marker pair
  (`<!-- mf:begin/end -->`); the existing modes and their tests stay green
  **unchanged**.
- **The entry-layer change is structural and touches Reviewed-adjacent
  files.** `tests/architecture_check.py` and `docs/architecture.md` are the
  enforcement of principles 1 and 2. Every current import must still pass and
  every current violation must still fail; the checker's existing tests stay
  green **unchanged** except where they name the removed exception (the test
  that proves `explore → data` is accepted via `ALLOWED_EXCEPTIONS` is
  replaced by the entry-layer equivalent, assertions carried over, never
  weakened; say so in Progress).
- **Tests that pass whatever the model does.** A shape-only test hides a wrong
  formula: AC1 compares `forward` with a hand-computed value for set weights
  (each of the four terms non-zero and distinct, so dropping one changes the
  value). Early stopping needs a fixture where the best epoch is known (a
  scripted sequence of validation losses is not available, so use a tiny
  fixture, a fixed seed and assert the relations among `best_epoch`,
  `len(val_rmse)` and `patience`, rather than hard-coded epoch counts).
- **Determinism claims.** AC6 needs identical lists across two runs in one
  process (same seed): `torch.manual_seed` plus a seeded `DataLoader`
  generator, `num_workers=0`. AC15 compares a committed block with a fresh run
  on the real data: CPU float results can differ across machines or torch
  builds, so the block rounds to 4 decimals; if AC15 proves machine-dependent
  the implementer records it in Progress rather than loosening the test
  silently.
- **Leakage.** `global_mean` from train only (AC7); validation rows filtered
  to warm users and items (AC8); the test period is never read (B11).
- **`torch.load` safety.** `weights_only=True` always (AC11 proves a pickled
  object is refused).
- **Training time and test time.** Unit tests train a few hundred rows for
  1–3 epochs; the real-data tests run a few epochs only. The full run is
  `explore --train` (live check).
- **`needs_data` and no-data runs.** In a worktree `data/` is absent: the real
  tests skip; the implementer sets `MOVIELENS_DIR` once for them.
- **Ruff `E,F,I,B,UP`**: fix code, no suppressions. No new dependency (torch
  declared at `pyproject.toml:14`).

## Verified against the codebase

Re-read on `main` at `eff6cb3` (§1–§4 merged):

- `tests/architecture_check.py:8-26` — `LAYERS` (config / pure / io; the pure
  line already lists `split`, `metrics`, `baseline`, `rerank`, `model`, `stats`;
  `explore` is listed under io), `ALLOWED_PROJECT` (`config`: none; `pure` and
  `io`: `{config, pure}`), `ALLOWED_EXCEPTIONS = {("explore", "data")}` (line
  26), `layer_of`, `FORBIDDEN_EXTERNAL`, `FORBIDDEN_TORCH_ATTRS = {"save",
  "load"}` and the torch alias tracking in `check_source`. `torch` itself is
  not forbidden for the pure layer, so `model.py` may import it.
- `tests/test_architecture.py:30-34,56-60,79-` — `test_compliant_snippets_pass`
  (line 34 asserts `explore` importing `data` is accepted through the
  exception), `test_violations_are_caught` (line 59 lists
  `("explore", "from movie_recommender import train\n")` as a violation, and
  line 60 `data` importing `explore`), `test_real_tree_is_compliant`, and
  `test_doc_layer_table_matches_checker` (parses `Modules (layer X): ...`
  lines). **Subtask 1 changes lines 34 and 59** (the entry layer makes
  `explore → train` legal and `explore → data` legal without an exception);
  the assertions are carried over to the entry-layer equivalents, not
  weakened.
- `docs/architecture.md:28,34-36,83-87` — principle 1's list of modules the
  pure core never imports (`data`, `train`, `coldstart` or `explore`), principle
  2's three layers and its three `Modules (layer …)` lines (`explore` under io),
  and the Recorded exceptions table with the one row `explore (io) imports data
  (io)`.
- `CLAUDE.md:154-165` — the Architecture module map (pure core list with
  `stats`, I/O list with `explore`, and the sentence about the one recorded
  exception).
- `src/movie_recommender/explore.py:1-140` — markers `BEGIN/END`,
  `SPLIT_BEGIN/END`, `BASELINE_BEGIN/END`; `K = 10`; `splice_block` and
  `write_block` with marker parameters; `split_and_val(ratings)` returning
  `(Split, EvalSet)`; `baseline_block(dataset)` (builds the validation
  recommendations with `recommend_popular`, evaluates with `evaluate`, renders
  with `render_results_markdown`); `main(argv)` with a `--write` option and a
  mutually exclusive group `--split` / `--baseline`, the three-way `if/elif/else`
  choosing block and markers, and **no keyword-only test injection yet**: this
  plan adds it for `--train` (`main(argv=None, *, train_config=None,
  checkpoint_path=None)`).
- `src/movie_recommender/metrics.py:19-137` — `recall_at_k`, `ndcg_at_k`,
  `intra_list_diversity`, `popularity_share`, frozen `Metrics`,
  `relevant_by_user`, `top_decile_items`, `evaluate`, `render_results_markdown`;
  `src/movie_recommender/baseline.py:7,17` — `popularity_ranking`,
  `recommend_popular(train, users, k, n_items)`: the pieces §6 reuses; §5 does
  not touch them.
- `src/movie_recommender/config.py:1-12` — `_REPO_ROOT`, `data_dir()`; no
  `checkpoint_dir()` yet. `.gitignore:12` already has `checkpoints/`.
- `src/movie_recommender/split.py:16-20,29,65-80` — frozen `Split` (`train`,
  `val`, `test`), `time_split(ratings, train_frac=0.8, val_frac=0.1)`,
  `RELEVANT_MIN_RATING = 4`, frozen `EvalSet` and `evaluation_set`. Frames have
  `user_idx`, `item_idx`, `rating`, `timestamp`.
- `src/movie_recommender/data.py:21-38,144` — `Dataset` with `ratings`,
  `n_users`, `n_items`; `load_dataset()`.
- `src/movie_recommender/stats.py:13-16,72` — `RATING_VALUES`, `_Rated`
  `Protocol`, `render_markdown(summary)`: the formatting style
  `render_mf_markdown` follows (thousands separators, fixed decimals).
- `notes/results.md` — the `baseline` block between `<!-- baseline:begin -->`
  and `<!-- baseline:end -->` (one row: popularity, 0.0961 / 0.1117 / 0.0434 /
  0.8271 / 1.0000, 69 users evaluated, 116 dropped) and a hand-written text
  around it; `--train --write notes/results.md` adds the `mf` block beside it
  without touching the baseline block.
- `tests/conftest.py`, `tests/fixtures.py`, `tests/test_explore.py` (the `block`
  and `split_block` fixtures, a 30-31 item `baseline_block` fixture and the
  marker cases) — the patterns the new tests follow.
- `pyproject.toml:14` — `"torch>=2.15.0"` is declared; `uv.lock` pins it. No
  new dependency.
- `REVIEW-POLICY.md` live-check rule 1 names `src/movie_recommender/train.py`
  and any `main()` entry; the Reviewed-tier "by meaning" list names `train.py`
  (it loads checkpoints with `torch.load`).

## Where this goes

- **Modules touched:** `tests/architecture_check.py` and
  `tests/test_architecture.py` (the entry layer, subtask 1);
  `docs/architecture.md` (principle 2, the `Modules` lines, the Recorded
  exceptions table), `CLAUDE.md` (Architecture module map);
  `src/movie_recommender/config.py` (`checkpoint_dir()`);
  `src/movie_recommender/stats.py` (`render_mf_markdown`);
  `src/movie_recommender/explore.py` (the `--train` mode); `README.md`
  (command block).
- **New modules:**
  - `src/movie_recommender/model.py` — pure core: the `MatrixFactorization`
    `nn.Module`, nothing else.
  - `src/movie_recommender/train.py` — I/O and orchestration: `TrainConfig`,
    `TrainResult`, `ratings_dataset`, `train_mf`, `save_checkpoint`,
    `load_model`; it never imports `data` or `split`.
  - `tests/test_model.py`, `tests/test_train.py`, `tests/test_train_real.py`
    (`needs_data`); `tests/test_stats.py` and `tests/test_explore.py` gain
    the new cases.
- **Why there:** the model is tensors in and out (principles 1, 9) and so pure
  core; the loop, seeds and checkpoint I/O are the I/O layer's job by
  principle 2's own description; the entry layer exists so that `explore` can
  wire `data` to `train` without a second recorded exception (the owner's
  decision, spec I7). `render_mf_markdown` sits in `stats.py` beside
  `render_markdown` (principle 6: `model.py` holds the model only). The
  checkpoint path is defined once, in `config` (principle 4).
- **Budget lines:** None.

## Subtasks

Each ends with `npm run verify` green and a commit `§5: <what>`.

1. **The entry layer** (B13–B15, AC17): tests first (`test_architecture.py`:
   entry accepted, each violation rejected, doc/checker consistency with the
   `entry` line, the Recorded exceptions table has no exception row), then
   the checker (`LAYERS`, `ALLOWED_PROJECT`; `ALLOWED_EXCEPTIONS` removed),
   `docs/architecture.md` (principle 2 wording: four layers; the `Modules`
   lines; the exceptions table back to "(none yet)") and the `CLAUDE.md`
   module map. Existing behaviour unchanged.
2. **`MatrixFactorization`** (B1–B3, AC1–AC3): tests first (`test_model.py`),
   then `model.py`.
3. **`checkpoint_dir()`** (B9): test first (`test_config.py`: default under
   the repo root, ends with `checkpoints`), then the function.
4. **Training** (B4–B8, AC4–AC11): tests first (`test_train.py`), in this
   order, each with its own commit if convenient: `ratings_dataset` (AC4);
   `save_checkpoint` / `load_model` including `weights_only` (AC11);
   `train_mf` core loop and `TrainResult` (AC5, AC7); warm-row validation
   (AC8); early stopping and best-state restore (AC9); determinism (AC6);
   the empty-input errors (AC10).
5. **`render_mf_markdown`** (B10): test first (AC12, exact string in
   `test_stats.py`), then the function.
6. **`explore --train`** (B11): tests first (`test_explore.py`: AC13, with an
   injected small `TrainConfig` and checkpoint path through keyword
   parameters of `main`, plus `--train` mutually exclusive with the other
   modes), then the mode with the `<!-- mf:begin/end -->` markers; update the
   README command block.
7. **Real data and notes** (B12, AC14, AC15): `tests/test_train_real.py`
   (`needs_data`, a few epochs), run once with `MOVIELENS_DIR` set to the main
   checkout's data; run the full `explore --train --write notes/results.md`;
   add the interpretation paragraph quoting only numbers in the block; record
   the wall-clock training time in Progress.

## Tests

| Behaviour | Test that fails if the line is mutated |
| --- | --- |
| B1 init, buffer | AC2: `global_mean` in `state_dict()` and not in `parameters()`; widths equal `dim` |
| B2 formula | AC1: hand-computed value with four distinct non-zero terms; dropping the mean, either bias or the dot product changes it |
| B2 shape/dtype/errors | AC1: `(B,)`, `float32`, batch of 1, unequal lengths raise, out-of-range index raises |
| B3 eval determinism | AC3: two calls equal |
| B5 dataset | AC4: dtypes, length, row by row |
| B6.1 seed | AC6: same seed identical lists, different seed different first loss |
| B6.2 train-only mean | AC7: fixture where train and train+val means differ |
| B6.5 warm rows | AC8: a validation row with a cold user or item leaves `n_val_rows` and `val_rmse` unchanged |
| B6.4 eval/no_grad | AC8: parameters unchanged by the validation pass |
| B6.6 early stopping | AC9: stops exactly `patience` epochs after the best; a tie is no improvement; `stopped_early` |
| B6.7 best state | AC9: returned model and checkpoint equal the best epoch's (recorded by a run with `max_epochs = best_epoch`) |
| B6.3 loss/optimiser | AC5: loss falls on a low-rank fixture and validation RMSE beats the baseline |
| B6.9 errors | AC10: empty train, no warm validation rows |
| B7 epoch loss | AC5/AC9: on a tiny fixture where one epoch is one batch (`batch_size` ≥ rows), `train_loss[0]` equals the MSE of the freshly seeded model on the training rows (recomputed in the test with the same seed); the batch-size weighting is checked with a fixture whose last batch is smaller |
| B8 save/load | AC11: `torch.equal` predictions; keys of the checkpoint; pickled extra object refused |
| B9 path | `test_config.py` |
| B10 text | AC12: exact string |
| B11 | AC13: file, markers, idempotent, other blocks untouched, modes mutually exclusive |
| B13–B15 | AC17: one violating snippet per rule; doc/checker consistency; exceptions table empty |
| real data | AC14, AC15: warm-row count equals §3's validation warm count, loss falls, RMSE below baseline, reload identical, block equals output |

Network and model calls: none.

## Validation

- `npm run verify` green.
- `npm run check:intent` PASS (or only the owed live check before the owner
  records it).
- With `MOVIELENS_DIR` set to the real data: `uv run pytest -q` passes with
  the `needs_data` tests running.
- Live check (owed: `train.py` and `explore.py` are named runtime paths).
  Owner steps, from the main checkout after merge (or the worktree with
  `MOVIELENS_DIR`): `uv run python -m movie_recommender.explore --train`,
  compare with the `mf` block in `notes/results.md`, check that
  `checkpoints/mf.pt` exists and is not tracked by git (`git status`), rerun
  and see the same numbers. You should see validation RMSE below the
  global-mean RMSE on the same rows, and the training loss lower at the last
  epoch than at the first.

## Assumptions I made

- `main` gets keyword-only parameters `train_config` and `checkpoint_path`
  for tests; the command line has no flags for them.
- `TrainResult` stores plain Python floats and lists (no tensors) so that the
  Markdown renderer stays pure and testable without torch.
- The default `TrainConfig` values are the spec's; the implementer does not
  tune them. If the real run misbehaves (for example no improvement over the
  baseline), the implementer reports it and stops rather than tuning on
  validation without the owner.
- The §4 structure of `explore.py` was re-read on `main` (see above); no
  further revision is expected before the implementer starts.

## Progress

<!-- The implementer appends here, one entry per phase: date, commits, what
shipped, test counts, anything that diverged from the plan. Nothing above
this line is the implementer's to edit. -->

### 2026-11-27: subtasks 1-7 (implementer)

Commits: `0775bb3` entry layer, then `fix long line`, `MatrixFactorization model
and checkpoint_dir`, `training loop, checkpoints, early stopping`,
`render_mf_markdown, explore --train, real-data tests, README`, and the notes
commit (`git log feat/5-matrix-factorization` has the hashes).

Shipped: the entry layer (`tests/architecture_check.py` has a fourth layer
`entry` = `explore`, `ALLOWED_EXCEPTIONS` removed; `docs/architecture.md`
principle 2, the `Modules` lines and "Recorded exceptions" back to "(none
yet)"; `CLAUDE.md` module map); `model.py`; `config.checkpoint_dir()`;
`train.py`; `render_mf_markdown` in `stats.py`; `explore --train` (keyword-only
`train_config`, `checkpoint_path` on `main`); README line; the `mf` block and an
interpretation paragraph in `notes/results.md`.

Tests: 214 passed, 15 skipped without data; 229 passed with
`MOVIELENS_DIR` set to the main checkout's data (the `needs_data` tests run,
including AC15: the committed block equals a fresh full run on this machine).

Real run (CPU, `explore --train`): about 7 s wall-clock for the whole command
(6 epochs; best epoch 3). Validation RMSE 0.9722 against the global-mean 1.0751
on 1,516 warm rows (9.6% better); training loss 1.1643 to 0.4375. The baseline
was beaten, so no stop was needed. Nothing was tuned.

Test change for the entry layer: in `test_compliant_snippets_pass` the
`explore -> data` assertion is kept (now accepted by the layer rule, not an
exception) and `explore -> train` and `explore -> config/metrics` are added;
in `test_violations_are_caught` the old `explore -> train` violation is
replaced by `train/metrics/config -> explore`, `train -> data` and
`coldstart -> train`, and `data -> explore` is kept. A new test asserts the
exceptions table is empty. Nothing was weakened.

Divergences: `render_mf_markdown(result)` takes the result only, not
`(result, config)` as the spec's B10 reads: no config value appears in the
block, so the parameter would be unused. Mutants run (each failed a test):
dropping the item bias, dropping the mean, `<=` for the early-stopping tie,
`weights_only=False`, the validation mean as `global_mean`, unweighted epoch
loss, no `eval()`, `io` allowed to import `entry`, `--train` fed the test frame.

### 2026-11-27: round 1 rework (implementer)

Commit: `§5: rework r1: tests for review findings, notes and CLAUDE.md wording`
(see `git log`). Findings 1-11 of `review.md` fixed, tests first where a test
was the fix: the layer checker now reports a project import whose target is
not in the layer table (`explore -> mystery`, `from .mystery import x`), and
`explore -> explore` is a tested violation; a test runs `--train` with no
keyword arguments and checks the default `TrainConfig()` and
`checkpoint_dir() / "mf.pt"`; the empty-train test matches "train has no
rows"; a test pins `val_rmse` to the root of the MSE; a test spies on
`DataLoader` and `AdamW` (shuffle, num_workers, generator seed 7, lr,
weight_decay 0.03); the item-embedding init std/mean is asserted; the `mf`
markers are asserted; the results paragraph no longer says "patience 3";
CLAUDE.md names `checkpoint_dir()`, the `stats` table and the entry layer's
only member; `render_mf_markdown` has the comment on its signature.
The `_warm_rows` duplication and the `mf` block were not touched.

Tests: 221 passed, 15 skipped without data. Mutants (full `uv run pytest -q`
without `MOVIELENS_DIR`, restored by copy), each now fails: A6 (entry may
import entry): `test_violations_are_caught[explore-...import explore]`; T9
(`if False`): `test_empty_train_raises`; T13 (`weight_decay=0.0`), T14
(`Adam`), T16 (`shuffle=False`), T17 (no generator), T18 (generator seed 0):
`test_loader_and_optimiser_are_built_as_specified`; T24 (no `sqrt`):
`test_val_rmse_is_the_root_of_the_mean_squared_error`; E2 (`model.pt`) and E3
(`max_epochs=1`): `test_train_defaults_are_the_default_config_and_checkpoint_path`;
E6 (`mf:start`): `test_mf_markers_are_the_documented_ones`; M2b (item std
0.2): `test_widths_and_init`; the restored `target_layer is not None` skip:
both `mystery` cases of `test_violations_are_caught`.

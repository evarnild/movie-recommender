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

- **Built on an unmerged base.** §4 (`blocked_by`) is being implemented now and
  adds `--baseline` to `explore.py`, a `<!-- baseline:begin/end -->` pair and
  possibly a helper for the split wiring. This plan relies on the current
  `explore.main` structure and on §4's results block in `notes/results.md`.
  **Re-read every item below on `main` after §4 merges, before the implementer
  starts, and revise this plan if any moved.** `--train` must join the
  mutually exclusive mode group that §4 builds (`--split`, `--baseline`).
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

Re-read on `main` at `6a69f59` (§4 **not merged**; items about §4 are cited
from its spec and plan and must be re-read as code after the merge):

- `tests/architecture_check.py:11-26` — `LAYERS` (config / pure / io, with
  `explore` listed under io), `ALLOWED_PROJECT` (`config`: none; `pure` and
  `io`: `{config, pure}`) and `ALLOWED_EXCEPTIONS = {("explore", "data")}`;
  `layer_of`; `FORBIDDEN_EXTERNAL`; `FORBIDDEN_TORCH_ATTRS = {"save",
  "load"}`; torch alias tracking in `check_source` (`import torch as t`,
  `from torch import save`). `torch` itself is not forbidden for the pure
  layer, so `model.py` may import it.
- `tests/test_architecture.py:11-79` — `test_no_absolute_paths`,
  `test_compliant_snippets_pass`, `test_violations_are_caught` (parametrised
  by module and source), `test_real_tree_is_compliant`, and
  `test_doc_layer_table_matches_checker` (parses lines of the form
  `Modules (layer X): ...`).
- `docs/architecture.md:24-38,84-87` — principle 1's wording, principle 2
  ("Three layers, bottom up…"), the three `Modules (layer …)` lines (`explore`
  is listed under io), and the Recorded exceptions table with the one row
  `explore (io) imports data (io)`.
- `src/movie_recommender/config.py:1-12` — `_REPO_ROOT`, `data_dir()`; no
  `checkpoint_dir()` yet. `.gitignore:12` already has `checkpoints/`.
- `src/movie_recommender/explore.py:15-18,21,39,46-` — markers
  (`BEGIN/END`, `SPLIT_BEGIN/END`), `splice_block`, `write_block` with marker
  parameters, and `main(argv)` whose `if args.split:` branch builds the split
  and evaluation sets. **§4 adds a third mode before this plan is built.**
- `src/movie_recommender/split.py:16-20,29` — frozen `Split` with `train`,
  `val`, `test` frames; `time_split(ratings)`. Frames have `user_idx`,
  `item_idx`, `rating`, `timestamp`.
- `src/movie_recommender/data.py:21-38,144` — `Dataset` with `n_users`,
  `n_items`, `ratings`; `load_dataset()`.
- `src/movie_recommender/stats.py:13-16,72` — `RATING_VALUES`, `_Rated`
  `Protocol`, `render_markdown(summary)`: the formatting style
  `render_mf_markdown` follows (thousands separators, fixed decimals).
- `tests/conftest.py:1-25` — the `needs_data` skip hook and its guard;
  `tests/fixtures.py` — `write_movielens`, 5 ratings (too few for splits);
  `tests/test_explore.py` — `block` and `split_block` fixtures (the latter
  with 20 ratings).
- `pyproject.toml:14` — `"torch>=2.15.0"` is declared; `uv.lock` pins it. No
  new dependency.
- `REVIEW-POLICY.md` live-check rule 1 names `src/movie_recommender/train.py`
  and any `main()` entry; the Reviewed-tier "by meaning" list names
  `train.py` (it loads checkpoints with `torch.load`).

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
- If §4's `explore.py` structure differs from this plan's reading, the
  coordinator revises this plan before the implementer starts.

## Progress

<!-- The implementer appends here, one entry per phase: date, commits, what
shipped, test counts, anything that diverged from the plan. Nothing above
this line is the implementer's to edit. -->

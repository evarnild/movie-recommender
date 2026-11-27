<!-- generated-by: movie-recommender/spec@0.3.0 -->
# §5 spec — Step 4: matrix factorisation in PyTorch

Accepted intent: [intent.md](intent.md)

Written against `main` at `758be3f`. §4 (`blocked_by`) is **not merged** and
§3 (its own blocker) is in review: this spec relies on §3's `Split` and on
§4's `explore --baseline` block and results note
(`intents/3-time-split/spec.md` B1, B10; `intents/4-…/spec.md` B11, B12).
If their reviews change those, this spec needs a revision before it is built.

## Sources that apply

| Source | What it settles |
| --- | --- |
| `docs/tutor-brief.md` → Step 4 | "`MatrixFactorization(n_users, n_items, dim=32)` with user and item embeddings, user and item biases and a global mean; `forward(users, items)` returns the predicted rating (dot product + biases)." "`train.py`: a `Dataset` of (user, item, rating) tensors and a `DataLoader` with shuffling; `MSELoss`, `AdamW` with weight decay; an epoch loop with validation RMSE, early stopping (patience 3), saving the best `state_dict`, and `torch.manual_seed`." Checkpoints: "training loss goes down; validation RMSE clearly beats the 'predict the global mean' baseline; a test checks the output shape; a test checks that a saved and reloaded model gives identical predictions." |
| `docs/tutor-brief.md` → Rules, point 7 | "never tune on the test set". |
| `docs/architecture.md` principles 1, 2 and Recorded exceptions | `model` is pure core (it may import `torch` but never `torch.save`/`torch.load`); `train` is the I/O and orchestration layer ("sets seeds and writes checkpoints"); one recorded exception, `explore → data`. `REVIEW-POLICY.md` names `train.py` as a live-check path and as Reviewed-tier "by meaning" because it loads checkpoints with `torch.load`. The owner chose (2026-11-27, "b /auto 5") a fourth **entry** layer over a second exception (I7, B13). |
| `intents/3-time-split/spec.md` B1, B5 | `Split.train`/`val`/`test` frames with the `Dataset.ratings` columns; indices are global, so a user or item absent from train still has an index (and an embedding that is never trained). |
| `intents/3-time-split/spec.md` B8 | Of 9,997 validation ratings on the real data, 8,481 involve a user or item absent from train: validation RMSE over all rows would mostly measure untrained embeddings. |
| `intents/4-…/spec.md` B11, B12 | `explore` is the one command that wires data to the pure code and writes the blocks of `notes/results.md` (I7 there: no new entry-point module). |
| `intents/5-…/intent.md` → Constraints | CPU-only torch; the suite trains only on a tiny synthetic fixture; model files under a gitignored directory; no new dependency (PyTorch is already declared). |

## Behaviour

**The model (pure, `model.py`)**

- **B1.** `MatrixFactorization(n_users, n_items, dim=32, global_mean=0.0)` is an
  `nn.Module` with: user and item `nn.Embedding` tables of width `dim`, user
  and item bias `nn.Embedding` tables of width 1, and `global_mean` held as a
  non-trainable buffer (so it is in the `state_dict`). Embeddings are
  initialised from `N(0, 0.1²)`, biases to zero.
- **B2.** `forward(users, items)` takes two `LongTensor`s of equal length `B`
  and returns a `float32` tensor of shape `(B,)`:
  `global_mean + user_bias[u] + item_bias[i] + dot(user_vec[u], item_vec[i])`.
  Unequal lengths, or an index outside the tables, raise (torch's own
  `IndexError`, or a `ValueError` for unequal lengths).
- **B3.** The model has no hidden state: in `eval()` mode the same inputs give
  the same outputs.

**Training (I/O layer, `train.py`)**

- **B4.** `TrainConfig` is a frozen dataclass with these defaults:
  `dim=32`, `lr=0.005`, `weight_decay=0.01`, `batch_size=1024`,
  `max_epochs=50`, `patience=3`, `seed=0`.
- **B5.** `ratings_dataset(frame)` returns a `torch.utils.data.Dataset` of
  `(user_idx, item_idx, rating)` where users and items are `int64` and the
  rating `float32`, built from a frame with the `Dataset.ratings` columns.
  `len` is the number of rows and item `i` is row `i`.
- **B6.** `train_mf(train, val, n_users, n_items, config, checkpoint_path)`
  returns a frozen `TrainResult` and leaves the **best** model on disk:
  1. `torch.manual_seed(config.seed)` is called first, and the `DataLoader`
     gets a `torch.Generator` seeded with `config.seed`; the loader shuffles
     each epoch.
  2. `global_mean` is the mean rating of `train` only.
  3. The loss is `MSELoss`; the optimiser is `AdamW(lr, weight_decay)`.
  4. Each epoch trains in `model.train()` mode, then evaluates validation in
     `model.eval()` under `torch.no_grad()`.
  5. The **validation rows** are the rows of `val` whose user and item both
     appear in `train` (I1). `val_rmse` is the root mean squared error on
     them; `baseline_rmse` is the RMSE of predicting the train mean on the
     same rows; `n_val_rows` counts them.
  6. Early stopping: the best epoch is the one with the lowest `val_rmse`;
     training stops after `patience` consecutive epochs without a **strict**
     improvement, or at `max_epochs`.
  7. The best state is written to `checkpoint_path` (B8) whenever an epoch
     improves, and the returned model state is the best one (not the last).
  8. `TrainResult` has: `train_loss` and `val_rmse` (one float per epoch run,
     lists), `best_epoch` (1-based), `baseline_rmse`, `n_val_rows`,
     `n_train_rows`, `stopped_early` (bool).
  9. An empty `val` after filtering (no warm rows), or an empty `train`,
     raises `ValueError`.
- **B7.** `train_loss` of an epoch is the mean per-row squared error over the
  epoch's batches (the batch losses weighted by batch size), computed in the
  same pass that trains.
- **B8.** `save_checkpoint(path, model, n_users, n_items, dim)` writes a
  dictionary with the `state_dict`, `n_users`, `n_items` and `dim` using
  `torch.save`, creating the parent directory; `load_model(path)` reads it with
  `torch.load(..., weights_only=True)` and returns a model in `eval()` mode
  with the same weights. A model saved and reloaded gives **identical**
  predictions (exactly equal tensors) on the same inputs.
- **B9.** The default checkpoint path is `checkpoints/mf.pt` under the
  repository root (a `config.py` function `checkpoint_dir()` alongside
  `data_dir()`, since `config` owns the paths); `checkpoints/` is already
  gitignored.

**Reporting (I/O, `explore.py`)**

- **B10.** `render_mf_markdown(result, config)` (pure, in `stats.py`, see I6)
  returns a Markdown block: a table with the number of
  training rows, validation rows used, epochs run, the best epoch, the first
  and last training loss, the best validation RMSE, the global-mean baseline
  RMSE on the same rows, and the improvement in percent.
- **B11.** `python -m movie_recommender.explore --train` loads the dataset,
  splits it (§3), trains with the default `TrainConfig`, writes the checkpoint
  and prints the B10 block. With `--write <path>` it writes the block between
  `<!-- mf:begin -->` and `<!-- mf:end -->` (the parameterised marker writer).
  It uses **train and validation only**; the test period is never read.
- **B12.** `notes/results.md` gets the generated `mf` block, plus a short
  hand-written paragraph that says whether validation RMSE beats the baseline
  and by how much, quoting only numbers in the block, and that the ranking
  comparison is step 5 (§6), not made here.

**The entry layer (owner's decision, I7)**

- **B13.** `docs/architecture.md` principle 2 describes **four** layers, bottom
  up: `config`; the pure core; I/O and orchestration (`data`, `train`,
  `coldstart`); and **entry**, which holds `explore` and is the only layer that
  may import from all the others (`config`, pure core and I/O). Dependencies
  point down only, and the entry layer is imported by nothing. The *Modules
  (layer …)* lines are updated (`explore` moves from `io` to a new `entry`
  line), and the **Recorded exceptions** row for `explore → data` is removed
  (the table is "(none yet)" again): the rule now covers it.
- **B14.** `tests/architecture_check.py` encodes B13: a new layer `entry`
  (`explore`) allowed to import `config`, `pure` and `io`; `ALLOWED_EXCEPTIONS`
  is removed (or left empty if the checker's tests need the mechanism, with
  the reason in a comment); the pure and I/O layers may not import `entry`;
  `config` imports nothing. Behaviour for existing code is unchanged: every
  current import still passes and every current violation still fails.
- **B15.** `CLAUDE.md` → Architecture and the `docs/architecture.md`
  module lists name the entry layer and say `explore` is its only member
  (the data, split, baseline and training commands of the project).

## Interpretations

- **I1.** Validation RMSE is computed only on validation rows whose user and
  item appear in train ("warm" rows), the same rule §3 uses to drop cold users
  and items from evaluation. On the real data that is about 1,500 of 9,997 rows
  (8,481 rows involve a cold user or item), so early stopping rests on a small
  sample, and the baseline is computed on the same rows. The alternative, all
  validation rows, would score untrained embeddings. **This is a point for the
  owner to confirm at the spec stop.**
- **I2.** `dim`, `lr`, `weight_decay`, `batch_size` are starting values from
  the brief's recipe (`dim=32`, AdamW, weight decay) and common practice, not
  tuned. Any later tuning is done on validation only and recorded in the
  notes; the spec does not promise a particular RMSE, only that it beats the
  baseline (AC9).
- **I3.** "Training loss goes down" is checked as: the last epoch's training
  loss is lower than the first epoch's, on the real data, and on a synthetic
  low-rank fixture (AC5).
- **I4.** Weight decay applies to all parameters (embeddings and biases) via
  AdamW's decoupled decay; the brief does not say otherwise.
- **I5.** `torch.load(..., weights_only=True)` is used so that a checkpoint
  cannot execute code on load; the checkpoint is a plain dictionary of tensors
  and ints.
- **I6.** `render_mf_markdown` lives in `stats.py` (pure), next to
  `render_markdown`, because `model.py` should hold the model only; `stats.py`
  already formats summary tables.
- **I7.** Wiring data to `train_mf` needs a module that imports both `data`
  and `train`. `explore` is that module (as in §4 I7). Importing `train` from
  `explore` is an I/O → I/O import that the layer table forbids. **Decided by
  the owner on 2026-11-27 ("b /auto 5"): option (b)**, a fourth layer "entry"
  holding `explore` (B13–B15), which replaces the recorded `explore → data`
  exception instead of adding a second one. This is a structural change
  made inside §5 because §5 is the change that needs it (principle 12); the
  plan lists it as its own subtask, and the review judges it as planned scope,
  not as refactoring mixed into a feature.

## Acceptance criteria

- **AC1** (B1, B2): output shape is `(B,)` and dtype `float32` for a batch of
  5 and for a batch of 1; the value equals a hand-computed
  `mean + b_u + b_i + u·v` for set weights; unequal lengths raise
  `ValueError`; an index outside the tables raises. Test:
  `tests/test_model.py`.
- **AC2** (B1): `global_mean` is in `state_dict()` and is not a parameter
  (not in `parameters()`); embedding widths match `dim`. Test:
  `tests/test_model.py`.
- **AC3** (B3): `eval()` gives equal outputs on two calls. Test:
  `tests/test_model.py`.
- **AC4** (B5): `ratings_dataset` yields the right `int64`/`float32` tensors
  and length, row by row. Test: `tests/test_train.py`.
- **AC5** (B6, B7): on a synthetic low-rank fixture, `train_loss` falls from
  the first to the last epoch and the best `val_rmse` is below
  `baseline_rmse`. Test: `tests/test_train.py`.
- **AC6** (B6.1): two runs with the same seed give identical `train_loss` and
  `val_rmse` lists, a different seed gives a different first loss. Test:
  `tests/test_train.py`.
- **AC7** (B6.2): the model's `global_mean` equals the mean of the train
  ratings, not of train plus validation. Test: `tests/test_train.py` (a
  fixture where the two means differ).
- **AC8** (B6.4, B6.5): validation uses only warm rows: a validation row with
  a cold user or item changes neither `n_val_rows` nor `val_rmse`; `eval()`
  and `no_grad` are used (the parameters do not change during validation).
  Test: `tests/test_train.py`.
- **AC9** (B6.6, B6.7): early stopping: with `patience=3` on a fixture whose
  validation RMSE stops improving, training stops exactly 3 epochs after the
  best one and `stopped_early` is true; with a strict-improvement tie it
  counts as no improvement; the model returned and the checkpoint on disk are
  the best epoch's (their predictions equal the model of the best epoch,
  recorded by a run with `max_epochs = best_epoch`), not the last's. Test:
  `tests/test_train.py`.
- **AC10** (B6.9): an empty `val` after filtering raises `ValueError`; an
  empty `train` raises. Test: `tests/test_train.py`.
- **AC11** (B8): `save_checkpoint` then `load_model` gives a model whose
  `forward` is exactly equal (`torch.equal`) to the original on a batch, in
  `eval()` mode; the checkpoint holds `n_users`, `n_items`, `dim`; a
  checkpoint with extra pickled objects is refused (`weights_only=True`).
  Test: `tests/test_train.py`.
- **AC12** (B10): `render_mf_markdown` on a fixed `TrainResult` gives the
  expected block (exact string). Test: `tests/test_stats.py`.
- **AC13** (B11): `explore --train --write` on a fixture directory trains for a
  couple of epochs (a small `TrainConfig` is injected through a module-level
  hook or argument documented in the plan), writes the checkpoint, creates the
  file with `mf` markers, keeps outside text on a second run and never
  touches other markers. Test: `tests/test_explore.py`.
- **AC14** (real data, `needs_data`, B6, B11): with the real files, validation
  rows used equals the warm-row count from §3's validation set, `train_loss`
  is lower at the last epoch than at the first, the best `val_rmse` is below
  `baseline_rmse`, and the checkpoint reloads with identical predictions.
  Test: `tests/test_train_real.py` (a few epochs, to keep it short).
- **AC15** (B12): the generated block in `notes/results.md` equals the output
  of B10 on a full run with the real data (same seed, same config). Test:
  `tests/test_train_real.py` (`needs_data`); the paragraph below is checked in
  review (pass 6).
- **AC16** (layering): `model` is accepted as pure core and `train` as I/O by
  `tests/test_architecture.py`; `model.py` never calls `torch.save` or
  `torch.load`. Test: `tests/test_architecture.py`.
- **AC17** (B13, B14): the checker accepts `explore` (entry) importing `data`,
  `train`, `split`, `stats` and `config`, and rejects, one snippet each: a pure
  module importing `explore`; an I/O module importing `explore`; `explore`
  importing a module missing from the layer table; `config` importing a
  project module; `train` importing `data` (I/O → I/O is forbidden again, with
  no exception). The doc/checker consistency test compares the `Modules (layer
  …)` lines including `entry`, and the Recorded exceptions table has no
  `explore → data` row. Test: `tests/test_architecture.py`.

## Non-functional

- **Boundaries:** `model.py` is pure core (torch tensors in and out, no file
  access); `train.py` sets the seed, owns the loop, the optimiser and the
  checkpoint I/O and never imports `data`; `explore.py` is the only wiring
  module; `config.py` owns the checkpoint path.
- **Data:** only aggregate numbers are written to `notes/`; the checkpoint
  holds the model weights, which encode ratings of 943 users, and stays under
  the gitignored `checkpoints/`; fixtures are synthetic. The licence forbids
  redistributing the data, and the weights are not committed.
- **Model use:** CPU only, no network, no external model; training time on the
  real data is expected to be well under a few minutes (measured, not assumed,
  in the Progress entry).
- **Autonomy:** the implementer adds `model.py`, `train.py`, the `--train`
  mode, `checkpoint_dir()`, `render_mf_markdown`, the entry layer (B13–B15),
  tests and notes. No new dependency (torch, NumPy and pandas are declared).

## Out of scope

- Ranking evaluation of the model, masking seen items, comparison with
  popularity (§6).
- BPR or any implicit-feedback loss, negative sampling (§6).
- Hyper-parameter search, learning-rate schedules, GPU, mixed precision.
- Test-period evaluation.
- Moving `coldstart` or any module into the entry layer (§8 decides its own
  placement).

## Assumptions I made

- `TrainResult` and `TrainConfig` are frozen dataclasses in `train.py`;
  `train_mf` takes frames with the `Dataset.ratings` columns, so it never
  imports `data` or `split`.
- A small `TrainConfig` is passed to the `--train` mode in tests through a
  parameter of `main`/a helper, not through extra command-line flags; the plan
  states the exact mechanism.
- The synthetic fixtures for training are a few hundred rows generated from a
  seeded low-rank matrix inside the test (no files).
- A live check is owed: `train.py` is a named live-check path and
  `explore.py` gains a mode. Suggested steps: `uv run python -m
  movie_recommender.explore --train` on the real data, compare with
  `notes/results.md`, check that `checkpoints/mf.pt` exists and that a rerun
  reproduces the same numbers.
- The Reviewed tier applies by meaning (`train.py` loads checkpoints with
  `torch.load`), so the owner reads the diff.
- The owner did not answer the validation-rows point (I1) with "b /auto 5";
  the spec keeps warm rows only, and the owner can still change it at the
  spec stop.
- §4 must be merged before this is built (`blocked_by: 4`, already recorded).

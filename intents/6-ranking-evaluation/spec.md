<!-- generated-by: movie-recommender/spec@0.3.0 -->
# §6 spec — Step 5: from rating prediction to ranking (MSE vs BPR)

Accepted intent: [intent.md](intent.md)

Written against `main` at `3924310`. §4 and §5 (`blocked_by: 5`, and §5 itself
on §4) are **not merged**: this spec relies on §4's `evaluate`/`Metrics`,
`recommend_popular`, `explore --baseline` and §5's `MatrixFactorization`,
`TrainConfig`, `train_mf`, checkpoint helpers, entry layer and `--train`
(`intents/4-…/spec.md` B5, B8, B9, B11; `intents/5-…/spec.md` B1–B9, B11,
B13). If their reviews change any of them, this spec needs a revision before it
is built.

## Sources that apply

| Source | What it settles |
| --- | --- |
| `docs/tutor-brief.md` → Step 5 | "5a: score all items for each user, mask train-seen items, take the top 10 and run the step-3 harness. Compare with popularity in `notes/results.md`." "Expected lesson: a model trained on rating error (MSE) often does **not** beat popularity on Recall@10 in MovieLens. Predicting ratings well is not the same as ranking well. Discuss why." "5b (recommended if 5a loses): switch to implicit feedback, where rated ≥ 4 counts as positive; sample negatives the user hasn't rated; train with the BPR loss, `-log(sigmoid(score_pos - score_neg))`; re-evaluate." Checkpoint: "a results table with popularity, MF with MSE and, if done, MF with BPR, on all five metrics." |
| `docs/tutor-brief.md` → Rules, point 7 | "Be honest about results. If a model doesn't beat the baseline, say so and use it as a lesson; never tune on the test set." |
| `intents/4-…/spec.md` B5, B8, B9 | `evaluate(recommendations, relevant_by_user, genres, popular, n_items, k)` → `Metrics`; `popularity_ranking`; `recommend_popular(train, users, k, n_items)` masks train items only. |
| `intents/3-time-split/spec.md` B7 | The users scored are `EvalSet.users` of the validation period (69 on the real data); `relevant` already drops cold users and items. |
| `intents/5-…/spec.md` B1–B9, B13 | `MatrixFactorization` (embeddings, biases, global-mean buffer), `TrainConfig`, `train_mf`, `save_checkpoint`/`load_model`, `checkpoint_dir()`, the entry layer holding `explore`. |
| `docs/architecture.md` principles 1, 2, 5 | Pure core never imports `os`, `pathlib`, `torch.save`/`torch.load`; I/O layer owns seeds, loops and checkpoints; no duplicated code. |

## Behaviour

**Scoring and ranking (pure)**

- **B1.** `MatrixFactorization.score_items(users)` (in `model.py`) takes a
  `LongTensor` of `U` user indices and returns a `float32` tensor of shape
  `(U, n_items)` whose entry `[i, j]` equals `forward(users[i], j)`. It runs in
  whatever mode the model is in and does no `no_grad` itself (the caller
  decides).
- **B2.** `seen_matrix(train, n_users, n_items)` (new pure module
  `ranking.py`) returns a boolean `(n_users, n_items)` array, `True` where
  `train` has a row for that user and item.
- **B3.** `top_k_masked(scores, seen, candidate, k)` (in `ranking.py`) takes a
  `(U, n_items)` score array, a `(U, n_items)` boolean `seen` array for the same
  users, a `(n_items,)` boolean `candidate` array, and returns a `(U, k)`
  integer array (or fewer columns when fewer than `k` items remain for every
  user is not required: see below) of item indices, best first. For each row
  an item is **eligible** when `candidate[item]` is true and `seen[row, item]`
  is false; the row holds the `k` eligible items with the highest scores, ties
  broken by the lower item index. A row with fewer than `k` eligible items is
  returned as a list of that length: the function returns
  `list[list[int]]`, not a rectangular array.
- **B4.** `warm_items(train, n_items)` (in `ranking.py`) returns the boolean
  `(n_items,)` array that is true for items with at least one row in `train`.
  Ranking candidates are the warm items (I1).
- **B5.** `recommend_by_scores(scores, users, train, n_users, n_items, k)` (in
  `ranking.py`) combines B2–B4 into a recommendation set (`dict[int,
  list[int]]`, §4's type) for `users` (the row `i` of `scores` is `users[i]`).

**Implicit feedback and BPR (I/O layer, `train.py`; sampling pure)**

- **B6.** `positive_pairs(train)` (pure, in `ranking.py`) returns the
  `(user_idx, item_idx)` pairs of `train` rows with `rating >=
  RELEVANT_MIN_RATING` (from `split.py`), as two aligned `int64` arrays, in
  row order.
- **B7.** `sample_negatives(users, rated, rng)` (pure, in `ranking.py`) takes the
  users of the positive pairs, a boolean `rated` matrix (B2's `seen`, so *any*
  train rating counts as rated, including ratings below 4), and a
  `numpy.random.Generator`; it returns one item index per entry, drawn
  uniformly from the items the user has **not** rated in train, by rejection
  (redrawing the entries that hit a rated item until none does). A user who has
  rated every item raises `ValueError`.
- **B8.** `bpr_loss(pos_scores, neg_scores)` (in `train.py`) returns
  `-logsigmoid(pos − neg).mean()` as a scalar tensor.
- **B9.** `train_bpr(train, val, n_users, n_items, config, checkpoint_path)`
  (in `train.py`) trains a `MatrixFactorization` with the BPR loss and returns
  a frozen `BprResult`:
  1. `torch.manual_seed(config.seed)`; a `Generator` seeded with
     `config.seed` for the loader; a `numpy.random.default_rng(config.seed +
     epoch)` for the negatives of epoch `epoch` (1-based), so negatives are
     redrawn every epoch and runs are reproducible.
  2. Each training example is a positive pair (B6) with its sampled negative;
     the score of a pair is `forward(user, item)` (the global mean and the user
     bias cancel in the difference, so only item bias and dot product matter).
  3. The optimiser is `AdamW(config.lr, config.weight_decay)`; batch size,
     `patience`, `max_epochs` come from `config` (same `TrainConfig` as §5).
  4. After each epoch, validation runs in `eval()` under `no_grad`: the
     **validation BPR loss** over the validation positives (rating `>=
     RELEVANT_MIN_RATING`) whose user and item appear in train ("warm"), each
     paired with one negative drawn once, before training, with
     `default_rng(config.seed)` from the items that user has not rated in
     train, and kept fixed for every epoch (I3).
  5. Early stopping and best-state restore as in §5 B6.6, B6.7: lowest
     validation BPR loss, strict improvement, `patience` epochs.
  6. `BprResult` has `train_loss` and `val_loss` (floats per epoch),
     `best_epoch`, `n_train_pairs`, `n_val_pairs`, `stopped_early`.
  7. Empty positives in `train`, or no warm validation positives, raise
     `ValueError`.
  8. The best state is written to `checkpoint_path` with §5's
     `save_checkpoint` (default `checkpoint_dir() / "mf_bpr.pt"`).

**The ranking comparison (entry layer, `explore.py`)**

- **B10.** `evaluate_ranking(...)` is not a new function: the comparison uses
  §4's `evaluate` unchanged, on the same validation `EvalSet.users`, the same
  `k = 10`, the same `popular` set (top decile by train count) and the same
  `relevant_by_user`, for three recommenders: popularity (`recommend_popular`),
  the MSE model of §5 and the BPR model (B9), each turned into a recommendation
  set with `recommend_by_scores` (the two models) from `score_items` under
  `eval()` and `no_grad`.
- **B11.** `render_ranking_markdown(rows, k, eval_set)` (pure, in
  `metrics.py`) takes `rows`, an ordered mapping `name → Metrics`, and returns
  a Markdown block: one row per recommender (`popularity`, `MF (MSE)`,
  `MF (BPR)`) with the five metrics as fractions with 4 decimals, the number of
  users scored, and under the table the number of validation users dropped for
  being absent from train.
- **B12.** `python -m movie_recommender.explore --rank` loads the dataset,
  splits it (§3), trains both models with the default configs (the MSE model by
  §5's `train_mf`, the BPR model by `train_bpr`), builds the three
  recommendation sets, evaluates and prints the B11 block. With `--write
  <path>` it writes it between `<!-- rank:begin -->` and `<!-- rank:end -->`.
  `--rank` is mutually exclusive with the other modes. The test period is never
  read.
- **B13.** `notes/results.md` gets the generated `rank` block, plus a
  hand-written section that says **plainly** which recommender wins on each of
  the five metrics, whether MF (MSE) beat popularity on Recall@10, whether BPR
  helped, and why in two or three sentences, quoting only numbers present in
  the block. It states that the comparison rests on a small set of scored users
  (the count from the block) and so is noisy, and that nothing was tuned.

## Interpretations

- **I1.** Ranking candidates are items with at least one train rating ("warm"
  items) for **every** recommender, MF included. A cold item's embedding is
  untrained and its score would be arbitrary, and it cannot be a hit because
  `relevant` drops cold items (§3 B7). Popularity already ranks unrated items
  last, so for it the rule changes nothing. Code comment at `warm_items`.
- **I2.** "Mask train-seen items" means the items the user has any train row
  for, whatever the rating (the same rule as §4's baseline).
- **I3.** Early stopping for BPR uses the validation BPR loss (not a ranking
  metric) because the ranking metrics rest on 69 users, and the BPR loss is the
  training objective on a larger sample of pairs. The negatives of the
  validation pairs are drawn once and kept fixed so that the validation loss is
  comparable between epochs. **This is a point for the owner to confirm at the
  spec stop.**
- **I4.** 5b is **included whatever 5a shows**: the brief makes it
  "recommended if 5a loses", the intent assumes it is done, and a
  three-row table with a BPR row is the checkpoint the brief names. If the
  MSE model already beats popularity the notes say so and still report BPR.
- **I5.** Negatives are sampled uniformly over unrated items (no popularity-
  weighted sampling); this is the plain BPR recipe of the brief.
- **I6.** `ranking.py` is a new **pure** module (arrays in, arrays and lists
  out), registered in the layer table and in `docs/architecture.md`'s
  `Modules (layer pure)` line with this change (principle 12). The MF model
  scoring (`score_items`) lives in `model.py` with the model.
- **I7.** The score of an item for a user is the full prediction (mean + user
  bias + item bias + dot product). Ranking per user is unaffected by the mean
  and the user bias; keeping the full prediction keeps `score_items` equal to
  `forward`, with one definition (principle 4).

## Acceptance criteria

- **AC1** (B1): `score_items` has shape `(U, n_items)`; every entry equals
  `forward` of the same pair, on a model with set weights; works in `eval()`
  under `no_grad`. Test: `tests/test_model.py`.
- **AC2** (B2, B4): `seen_matrix` marks exactly the train pairs (including a
  rating of 1); `warm_items` marks exactly items with a train row and not one
  that appears only in validation. Test: `tests/test_ranking.py`.
- **AC3** (B3): `top_k_masked` on a hand-built score matrix: skips seen items,
  skips non-candidates, returns the `k` highest in order, breaks a tie by the
  lower index, returns fewer than `k` when fewer are eligible, and returns an
  empty list for a user with none. Test: `tests/test_ranking.py`.
- **AC4** (B5): `recommend_by_scores` maps rows to the right `user_idx` and
  gives the expected lists on a fixture where the best unmasked item differs per
  user. Test: `tests/test_ranking.py`.
- **AC5** (B6): `positive_pairs` keeps ratings 4 and 5, drops 3 and below, in
  row order. Test: `tests/test_ranking.py`.
- **AC6** (B7): `sample_negatives` never returns an item the user rated (checked
  over many draws on a fixture where a user has rated all but two items,
  including a rating of 1), returns one per entry, is reproducible with the same
  seed, differs with another seed, and raises for a user who rated every item.
  Test: `tests/test_ranking.py`.
- **AC7** (B8): `bpr_loss` is `ln 2` when `pos == neg`, falls as `pos − neg`
  grows, equals a hand-computed value for given scores, and does not overflow
  for a difference of ±1000. Test: `tests/test_train.py`.
- **AC8** (B9.1–B9.5): on a synthetic fixture where each user likes a clear
  subset of items, training loss falls from the first to the last epoch; after
  training, positives score above sampled negatives for most pairs (pairwise
  accuracy above 0.9); two runs with the same seed give identical `train_loss`
  and `val_loss`; early stopping stops exactly `patience` epochs after the best
  one; the returned model and the checkpoint are the best epoch's. Test:
  `tests/test_train.py`.
- **AC9** (B9.4): validation pairs use only warm positives and their negatives
  stay fixed across epochs (the same `val_loss` for an unchanged model on two
  evaluations). Test: `tests/test_train.py`.
- **AC10** (B9.7): the two `ValueError` cases. Test: `tests/test_train.py`.
- **AC11** (B11): `render_ranking_markdown` on fixed `Metrics` values gives the
  expected block (exact string, three distinct rows). Test:
  `tests/test_metrics.py`.
- **AC12** (B12): `explore --rank --write` on a fixture directory with a small
  injected `TrainConfig` creates the file with `rank` markers, keeps outside
  text on a second run, never touches other markers, and is mutually exclusive
  with the other modes. Test: `tests/test_explore.py`.
- **AC13** (real data, `needs_data`, B10, B12): with the real files, the three
  recommenders are scored on the same users as §4's baseline; every metric is
  in `[0, 1]`; no recommended item is one the user has in train, and every
  recommended item is warm; the popularity row equals §4's baseline row. Test:
  `tests/test_rank_real.py`.
- **AC14** (B13): the generated block in `notes/results.md` equals the output
  of B11 on a full run with the real data; the hand-written section is checked
  in review (pass 6: every number it quotes is in the block, and its claims
  about who wins match the block). Test: `tests/test_rank_real.py`
  (`needs_data`).
- **AC15** (layering, I6): `ranking` is accepted as pure core; `train.py`
  imports `ranking` and `split` (pure) and not `data`; `explore` (entry)
  imports `train`, `ranking`, `metrics`, `baseline`. Test:
  `tests/test_architecture.py`.

## Non-functional

- **Boundaries:** `ranking.py` and the model's `score_items` are pure; BPR
  training and checkpoints are in `train.py`; wiring and printing in `explore`.
- **Data:** only aggregate metrics are written to `notes/`; the BPR checkpoint
  stays under the gitignored `checkpoints/`.
- **Model use:** CPU only, no network; the full `--rank` run trains two models
  and is expected to take longer than `--train` alone (measured in the Progress
  entry, not assumed).
- **Autonomy:** the implementer adds `ranking.py`, `score_items`, `bpr_loss`,
  `train_bpr`, `render_ranking_markdown`, the `--rank` mode, tests and notes;
  the layer table gains `ranking`. No new dependency.

## Out of scope

- Hyper-parameter search, other ranking losses (WARP, listwise), popularity-
  weighted negatives, ranking-metric early stopping.
- Test-period evaluation, per-user breakdowns, significance tests.
- Re-ranking for diversity (§7).

## Assumptions I made

- `BprResult` is a frozen dataclass in `train.py`; `train_bpr` takes frames with
  the `Dataset.ratings` columns, so it never imports `data`.
- `list[list[int]]` rows from `top_k_masked` are the natural fit for §4's
  recommendation-set type (a dict of lists).
- A live check is owed (`train.py` and `explore.py` are named runtime paths);
  steps: `uv run python -m movie_recommender.explore --rank` on the real data,
  compare with `notes/results.md`, rerun and see the same numbers. The review
  tier is Reviewed by meaning (`train.py` loads checkpoints).
- §5 must be merged before this is built (`blocked_by: 5`, already recorded).

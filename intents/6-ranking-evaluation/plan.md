<!-- generated-by: movie-recommender/build-plan@0.3.0 -->
# §6 plan — Step 5: from rating prediction to ranking (MSE vs BPR)

Intent: [intent.md](intent.md) · Spec: [spec.md](spec.md)

Approved before any code exists. If the plan turns out wrong mid-execution,
stop, fix the plan, and re-approve — don't push through.

## Goal

Add a pure `ranking.py` (seen matrix, warm items, masked top-k, positive pairs,
negative sampling, recommendations from scores), `MatrixFactorization.score_items`,
the BPR loss and `train_bpr` in `train.py`, `render_ranking_markdown` in
`metrics.py`, and `explore --rank`, then write the three-row comparison
(popularity, MF-MSE, MF-BPR) and its honest reading into `notes/results.md`.
This is every outcome bullet of the intent and B1–B13 of the spec.

## Risks

- **§4 and §5 merged (re-read 2026-11-30 on `main` at `6c18d9b`).** The items
  below were re-read there as code, replacing the earlier citations from their
  specs and plans. Three facts from the real code change how §6 is built:
  `train_mf` returns only a `TrainResult` and leaves the best model on disk, so
  `--rank` loads the MSE model with `load_model(path)` after `train_mf`; the
  `main` injection parameters today are `train_config` and `checkpoint_path`
  (no BPR path yet); and `_warm_rows` lives privately in `train.py`.
- **One home for the warm-row rule (principle 5).** §5's review noted that
  `train._warm_rows` restates `split.evaluation_set`'s cold rule. B9.4 needs the
  same rule for validation positives. Move the rule to one pure function in
  `ranking.py` (`warm_rows(val, train)`), have `train_mf` and `train_bpr` both
  use it, and delete the private copy. Every existing `test_train.py` case stays
  green **unchanged**; this is the only edit to §5's code beyond `train.py`'s new
  function and `model.py`'s `score_items`.
- **Masking mistakes silently inflate or deflate scores.** The mask is
  "any train rating" (not only ratings ≥ 4); validation-only items must stay
  rankable (§4 AC8's rule); cold items are excluded as candidates for every
  recommender. Tests use a user with a rating of 1 on an item, an item seen
  only in validation, and an item absent from train, each with a score that
  would win if unmasked.
- **Tests that pass whatever the code does.** Ties (lower index), fewer than
  `k` eligible items, rows for different users, and a score matrix whose best
  unmasked item differs per user. For `sample_negatives`, a fixture where a
  user has rated all but two items proves "never a rated item" (the draw hits
  a rated item most of the time without the rejection loop).
- **BPR numerical stability and sign.** `-logsigmoid(pos - neg)`, not
  `-log(sigmoid(...))`; a test with ±1000 differences; the sign is pinned by a
  hand value (`ln 2` at equal scores) and monotonic decrease as `pos - neg`
  grows.
- **Determinism.** Torch seed, a seeded loader generator, per-epoch numpy
  generators (`seed + epoch`) for negatives, and fixed validation negatives
  (AC8, AC9).
- **Leakage and honesty.** Negatives and positives come from `train` only; the
  test period is never read; nothing is tuned. If MF does not beat popularity,
  the notes say so (that is the expected lesson); if it does, they say that.
  The implementer must not tune to improve a row.
- **Small evaluation set.** 69 scored users: differences between rows can be
  noise. The notes must say so, quoting the block's own count.
- **Training time.** `--rank` trains two models; the unit tests train a few
  hundred rows for 1–3 epochs. Measure and record the wall-clock time of the
  full run.
- **Ruff `E,F,I,B,UP`**: fix code, no suppressions. No new dependency.

## Verified against the codebase

Re-read on `main` at `6c18d9b` (§1–§5 merged):

- `src/movie_recommender/model.py:7-40` — `MatrixFactorization(n_users, n_items,
  dim=32, global_mean=0.0)` with `user_emb`, `item_emb`, `user_bias`,
  `item_bias` (an `nn.Embedding` of width 1 each) and the `global_mean`
  buffer; `forward(users, items)` checks equal shapes and returns
  `global_mean + user_bias + item_bias + dot` of shape `(B,)`. `score_items`
  does not exist yet; it must equal `forward` entry by entry (B1, I7).
- `src/movie_recommender/train.py:19-66,72-` — frozen `TrainConfig` (`dim=32`,
  `lr=0.005`, `weight_decay=0.01`, `batch_size=1024`, `max_epochs=50`,
  `patience=3`, `seed=0`), frozen `TrainResult` (plain floats and lists:
  `train_loss`, `val_rmse`, `best_epoch`, `baseline_rmse`, `n_val_rows`,
  `n_train_rows`, `stopped_early`), `ratings_dataset(frame)`,
  `save_checkpoint(path, model, n_users, n_items, dim)`, `load_model(path)`
  (`weights_only=True`, returns the model in `eval()`), `_warm_rows(val, train)`
  and `train_mf(train, val, n_users, n_items, config, checkpoint_path)`:
  `torch.manual_seed`, train-only mean, `AdamW`, seeded `DataLoader`, strict
  improvement, `patience`, a checkpoint on each improvement, **returns only
  `TrainResult`**. The checkpoint format is model-agnostic for this
  architecture, so `load_model` loads a BPR checkpoint too.
- `src/movie_recommender/config.py:15` — `checkpoint_dir()` (`<repo>/checkpoints`,
  gitignored at `.gitignore:12`).
- `src/movie_recommender/explore.py:34-42,90-140` — marker pairs `BEGIN`,
  `SPLIT_*`, `BASELINE_*`, `MF_*`; `K = 10`; `split_and_val`, `baseline_block`,
  `mf_block(dataset, config, checkpoint_path)`; `main(argv=None, *,
  train_config=None, checkpoint_path=None)` with `--write` and a mutually
  exclusive group `--split` / `--baseline` / `--train`, an `if/elif` chain
  choosing block and markers, and `train_config or TrainConfig()` /
  `checkpoint_path or checkpoint_dir() / "mf.pt"` for `--train`. `--rank` joins
  the group with `RANK_BEGIN`/`RANK_END`, and `main` gains a keyword-only
  `bpr_checkpoint_path` (default `checkpoint_dir() / "mf_bpr.pt"`); the MSE model
  uses the existing `train_config`/`checkpoint_path`.
- `src/movie_recommender/metrics.py:19-137` — `recall_at_k`, `ndcg_at_k`,
  `intra_list_diversity`, `popularity_share`, frozen `Metrics`,
  `relevant_by_user(relevant)`, `top_decile_items(train, n_items)`,
  `evaluate(recommendations, relevant_by_user, genres, popular, n_items, k)`,
  `render_results_markdown(metrics, k, eval_set)` (one row, "popularity");
  `render_ranking_markdown` goes beside it. `src/movie_recommender/baseline.py:7,17`
  — `popularity_ranking`, `recommend_popular(train, users, k, n_items)`.
- `src/movie_recommender/split.py:16-20,29,65-80` — `Split`, `time_split`,
  `RELEVANT_MIN_RATING = 4`, frozen `EvalSet` (`relevant`, `users`, the counts)
  and `evaluation_set`.
- `src/movie_recommender/stats.py:114` — `render_mf_markdown(result)` (takes the
  result only; the formatting style `render_ranking_markdown` follows).
- `tests/architecture_check.py:8-26` — four layers: `LAYERS` = config /
  pure (`split`, `metrics`, `baseline`, `rerank`, `model`, `stats`) / io (`data`,
  `train`, `coldstart`) / entry (`explore`); `ALLOWED_PROJECT` with `entry`
  allowed to import config, pure and io; a project import whose target is not in
  the table is a violation (§5 AC17), so `ranking` **must** be added to
  `LAYERS["pure"]` and to `docs/architecture.md`'s `Modules (layer pure)` line
  or `train.py`/`explore.py` importing it fails the real-tree test.
- `docs/architecture.md` — four layers, the `Modules (layer …)` lines, an empty
  Recorded exceptions table; `CLAUDE.md` Architecture map (four layers).
- `notes/results.md` — the `baseline` block (popularity: 0.0961 / 0.1117 /
  0.0434 / 0.8271 / 1.0000, 69 users evaluated, 116 dropped) and the `mf` block
  (RMSE 0.9722 vs 1.0751, 9.6%), each between its own markers, with hand-written
  text around them; `--rank --write notes/results.md` adds a `rank` block
  without touching the others.
- `tests/test_train.py`, `tests/test_train_real.py`, `tests/test_explore.py`
  (`block`, `split_block`, `baseline_block`, `mf_data` fixtures and the
  injection pattern), `tests/test_model.py`, `tests/fixtures.py`,
  `tests/conftest.py` — the patterns the new tests follow.
- `pandas` 3.x, `numpy` 2.x, `torch>=2.15.0` per `pyproject.toml` / `uv.lock`.
  No new dependency.

## Where this goes

- **Modules touched:** `src/movie_recommender/model.py` (`score_items`),
  `src/movie_recommender/train.py` (`bpr_loss`, `BprResult`, `train_bpr`, and
  `_warm_rows` replaced by the shared `ranking.warm_rows`),
  `src/movie_recommender/metrics.py` (`render_ranking_markdown`),
  `src/movie_recommender/explore.py` (the `--rank` mode),
  `tests/architecture_check.py` and `docs/architecture.md` (`ranking` in the
  pure layer), `README.md`, `CLAUDE.md` module map.
- **New modules:**
  - `src/movie_recommender/ranking.py` — pure core: seen matrix, warm items,
    masked top-k, positive pairs, negative sampling, recommendations from
    scores. One job: turn scores and train rows into ranked recommendation
    lists and BPR training pairs.
  - `tests/test_ranking.py`, `tests/test_rank_real.py` (`needs_data`);
    `tests/test_model.py`, `tests/test_train.py`, `tests/test_metrics.py` and
    `tests/test_explore.py` gain the new cases.
- **Why there:** the masking, ranking and sampling are logic over arrays with
  no I/O, so they belong in the pure core (principles 1, 3, 9); BPR training
  owns seeds and checkpoints, so it belongs next to `train_mf` in `train.py`
  (principle 2); the wiring of data, two trainings and the report is
  `explore` (entry layer). `ranking.py` is separate from `baseline.py`
  (popularity only) and `metrics.py` (measuring) by job (principle 6).
  `recommend_by_scores` and `recommend_popular` both produce §4's
  recommendation set from different scores; the masking logic is shared
  through `seen_matrix`/`top_k_masked`, not copied (principle 5); if
  `recommend_popular` can be re-expressed over them without changing its
  tests, the implementer may do so and record it in Progress, otherwise it
  stays as §4 left it.
- **Budget lines:** None.

## Subtasks

Each ends with `npm run verify` green and a commit `§6: <what>`.

1. **`ranking.py` masking and top-k** (B2–B5): tests first (`test_ranking.py`:
   AC2–AC4), then `seen_matrix`, `warm_items`, `top_k_masked`,
   `recommend_by_scores`, and the shared `warm_rows(val, train)` (tests first:
   the rule of `train._warm_rows`, user and item both in train; then switch
   `train_mf` to it and delete `_warm_rows`, existing `test_train.py` cases
   unchanged); register `ranking` in the layer table (`LAYERS["pure"]`) and in
   `docs/architecture.md`'s `Modules (layer pure)` line, and add it to the
   `CLAUDE.md` map.
2. **Implicit feedback and negatives** (B6, B7): tests first (AC5, AC6), then
   `positive_pairs` and `sample_negatives`.
3. **`score_items`** (B1): test first (`test_model.py`: AC1), then the method.
4. **BPR** (B8–B9): tests first (`test_train.py`: AC7, AC8, AC9, AC10), then
   `bpr_loss`, `BprResult` and `train_bpr`.
5. **Ranking report** (B11): test first (AC11, exact string), then
   `render_ranking_markdown`.
6. **`explore --rank`** (B10, B12): tests first (`test_explore.py`: AC12, a
   small injected `TrainConfig` and checkpoint paths, mutual exclusion with
   the other modes), then the mode with the `<!-- rank:begin/end -->`
   markers; README and `CLAUDE.md` updates.
7. **Real data and notes** (B13, AC13, AC14): `tests/test_rank_real.py`
   (`needs_data`), run once with `MOVIELENS_DIR` set to the main checkout's
   data; run the full `explore --rank --write notes/results.md`; write the
   hand-written section plainly, quoting only numbers in the block; record the
   wall-clock time in Progress.

## Tests

| Behaviour | Test that fails if the line is mutated |
| --- | --- |
| B1 | AC1: every entry equals `forward` of the pair; set weights; eval + no_grad |
| B2 | AC2: exactly the train pairs, including a rating of 1 |
| B4 | AC2: a validation-only item is not warm; an item with a train row is |
| B3 | AC3: seen skipped, non-candidates skipped, order, tie by lower index, fewer than `k`, empty row |
| B5 | AC4: row-to-user mapping with the best unmasked item differing per user |
| B6 | AC5: 4 and 5 kept, 3 dropped, row order |
| B7 | AC6: never a rated item over many draws (user rated all but two), one per entry, same seed same draw, other seed differs, user with all rated raises |
| B8 | AC7: `ln 2` at equal scores, monotone, hand value, ±1000 stable |
| B9.1–B9.5 | AC8: loss falls, pairwise accuracy above 0.9 on a clear fixture, determinism, early stop exactly `patience` after the best, best state restored |
| B9.4 | AC9: warm positives only; fixed validation negatives (same loss on two evaluations) |
| B9.7 | AC10: both `ValueError`s |
| B11 | AC11: exact string with three distinct rows |
| B12 | AC12: markers, idempotent, other blocks untouched, mutual exclusion |
| B10, B12 on real data | AC13: same users as §4's baseline, metrics in `[0,1]`, no train item recommended, all items warm, popularity row equals §4's |
| B13 | AC14: block equals generated output; prose checked in review |
| layering | AC15: `test_architecture` over the real tree |

Network and model calls: none.

## Validation

- `npm run verify` green.
- `npm run check:intent` PASS (or only the owed live check before the owner
  records it).
- With `MOVIELENS_DIR` set to the real data: `uv run pytest -q` passes with the
  `needs_data` tests running.
- Live check (owed: `train.py` and `explore.py` are named runtime paths).
  Owner steps, from the main checkout after merge (or the worktree with
  `MOVIELENS_DIR`): `uv run python -m movie_recommender.explore --rank`,
  compare with the `rank` block in `notes/results.md`, check `checkpoints/`
  holds both `mf.pt` and `mf_bpr.pt` and `git status` shows them untracked and
  ignored, rerun and see the same numbers. You should see three rows with the
  same 69 scored users, the popularity row equal to §4's, and a hand-written
  section that names the winner on each metric in line with the table.

## Assumptions I made

- `train_bpr` takes the same `TrainConfig` as `train_mf`; the BPR default
  checkpoint path is `checkpoint_dir() / "mf_bpr.pt"`.
- `main`'s keyword-only test injection is `train_config` and `checkpoint_path`
  today (§5); `--rank` reuses both for the MSE model and the shared config, and
  adds `bpr_checkpoint_path` for the BPR checkpoint (default
  `checkpoint_dir() / "mf_bpr.pt"`).
- Wall-clock time and any run-to-run variation are recorded in Progress; if the
  committed `rank` block proves machine-dependent (AC14), the implementer says
  so rather than loosening the test.
- The §4 and §5 code was re-read on `main` (see above); no further revision is
  expected before the implementer starts.

## Progress

<!-- The implementer appends here, one entry per phase: date, commits, what
shipped, test counts, anything that diverged from the plan. Nothing above
this line is the implementer's to edit. -->

### 2026-11-30: subtasks 1-7 (implementer)

Commits: `2a67b5c` ranking.py masking, top-k, shared `warm_rows`; `2e1d339` positive pairs and
negatives; `1abb136` `score_items`; `b6608ee` BPR; `922e2b7` `render_ranking_markdown`;
`8ee81ad` `explore --rank`; `0056f42` real-data tests, notes, progress.

- Shipped: `ranking.py` (`warm_rows`, `seen_matrix`, `warm_items`, `top_k_masked`,
  `recommend_by_scores`, `positive_pairs`, `sample_negatives`), registered in
  `LAYERS["pure"]`, `docs/architecture.md` and the `CLAUDE.md` map;
  `train._warm_rows` deleted, `train_mf` uses `ranking.warm_rows`, existing
  `test_train.py` cases unchanged; `MatrixFactorization.score_items`; `bpr_loss`,
  `BprResult`, `train_bpr`; `metrics.render_ranking_markdown`; `explore --rank`
  (`rank_block`, `model_recommendations`, keyword-only `bpr_checkpoint_path`);
  `tests/test_rank_real.py`; the `rank` block and prose in `notes/results.md`; README.
- Tests: 263 passed, 19 skipped without data; 282 passed with `MOVIELENS_DIR` set to
  the main checkout's data (the `needs_data` tests run).
- Real run: `explore --rank --write notes/results.md` took about 24 s wall-clock
  (both models, CPU); a second run gave a byte-identical file. Result: popularity
  wins Recall@10 and Diversity, MF (BPR) wins NDCG@10 and Coverage, MF (MSE) has the
  lowest Popularity share; 69 users scored. Nothing was tuned.
- Divergences: `recommend_popular` was left as §4 wrote it (not re-expressed over
  `top_k_masked`). `render_ranking_markdown` shows the dropped-user count once under
  the table (spec B11) rather than as a column. AC13's "popularity row equals §4's"
  is checked against the committed baseline block's first four columns.

### 2026-11-30: round 1 rework (implementer)

Commits: `a1c598d` tests (train_bpr loader/optimiser/zero_grad/step wiring, rated mask and
`n_train_pairs`, first validation loss, sampler uniformity 45-55%, `model_recommendations`
returns K items, `recommend_popular` inputs, shape guards with real messages, `Recall@5`
header, full popularity row against the baseline block); `0ce1212` notes (disclosure that both
models early-stop on the validation period the table scores and popularity has no such
selection; the RMSE numbers dropped from the ranking prose), `ranking` in architecture
principle 1, the skipped count above corrected to 19; a final commit adds the direct
`top_k_masked` row-count case that the first run showed was missing.

- Tests: 270 passed, 19 skipped without data. The `rank` block was not regenerated.
- Mutants (full `uv run pytest -q`, no `MOVIELENS_DIR`), all killed: R06 (test_top_k_masked_rejects_mismatched_shapes;
  first survived because numpy's broadcast error also contains "shapes", fixed by matching
  "do not agree" and adding a row-count case), R13 (test_recommend_by_scores_rejects_misaligned_rows_and_bad_k),
  R23 and R24 (test_sample_negatives_never_returns_a_rated_item_and_hits_both_free_ones),
  T10, T16, T17, T19, T33, T34 (test_bpr_loader_and_optimiser_are_built_as_specified_and_step_once_per_batch),
  T11 and T29 (test_bpr_negatives_see_every_train_rating_and_pair_count_is_positives_only),
  T12 (test_bpr_first_validation_loss_uses_the_seeded_model_and_seeded_negatives),
  E03 (test_model_recommendations_return_k_items_per_user),
  E09 (test_rank_gets_the_popularity_inputs_of_the_baseline), X06 (test_render_ranking_markdown_exact).

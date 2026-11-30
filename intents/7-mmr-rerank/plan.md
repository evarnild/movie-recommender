<!-- generated-by: movie-recommender/build-plan@0.3.0 -->
# §7 plan — Step 6: diversity re-ranking with MMR

Intent: [intent.md](intent.md) · Spec: [spec.md](spec.md)

Approved before any code exists. If the plan turns out wrong mid-execution,
stop, fix the plan, and re-approve — don't push through.

## Goal

Add a pure `rerank.py` (min-max relevance, genre-Jaccard and cosine similarity
matrices, greedy MMR for one user and for a set of users), an I/O `plots.py`
(the accuracy-versus-diversity figure and its PNG writer), `render_mmr_markdown`
in `metrics.py` and `explore --mmr`, then run the λ sweep on the BPR model's top
50, commit `notes/accuracy_vs_diversity.png`, and write the `mmr` block and its
honest reading into `notes/results.md`. This is every outcome bullet of the
intent and B1–B14 of the spec.

## Risks

- **§4, §5 and §6 merged (re-read 2026-11-30 on `main` at `7e7d03f`).** The
  items below were re-read there as code, replacing the earlier citations from
  their specs and plans. Four facts from the real code shape §7: `rank_block`
  trains both models inline and returns only the rendered block, so §7 needs its
  own small helper that returns the BPR model's scores (it must not duplicate
  `rank_block`'s training lines more than needed: share a helper if it can be
  done without changing `--rank`'s tests); `recommend_by_scores` and
  `model_recommendations` return **lists only** (no scores) with `K = 10`, so the
  top-50 candidates with their scores come from `score_items` + `seen_matrix` +
  `warm_items` + `top_k_masked(k=50)` directly and the scores are read back from
  the score matrix; `render_ranking_markdown` takes a name-to-`Metrics` mapping
  (`render_mmr_markdown` is a sibling for `(similarity, λ, Metrics)` rows); and
  the BPR model's item embedding table is `model.item_emb.weight`.
- **Greedy-algorithm slips that a plain example hides.** The penalty is
  `max` over picked items (not mean or sum); the first pick has penalty 0; the
  tie rule is the earlier candidate; `λ = 1.0` must ignore the similarity
  matrix entirely. Toy examples: five candidates with relevance and similarity
  chosen so that `λ = 0.5` picks a different third item than the top-3, a
  similarity matrix that would reorder the top 10 if it were used at `λ = 1.0`,
  a tie in the objective, and fewer candidates than `k`.
- **Normalisation edge cases.** All scores equal (division by zero), a single
  candidate, and two users whose scores differ only by a scale factor (same
  list expected).
- **Similarity direction.** Jaccard similarity vs distance sign errors flip the
  trade-off: AC2 pins `1 − similarity` equal to the distance
  `intra_list_diversity` computes for the same list, and AC5 shows diversity
  rising as `λ` falls using §4's function itself (not a copy).
- **A chart test that proves nothing.** Do not assert on pixels; assert on the
  plotted arrays, annotation texts, labels and the PNG signature, and mutate
  them (swap x and y, drop the coverage text).
- **Matplotlib backend and global state.** Force `Agg` before pyplot imports in
  `plots.py`; close figures in tests; no `plt.show()`.
- **Binary file in git.** The PNG is committed; its bytes can differ between
  matplotlib versions. The tests check the data behind the figure and that the
  PNG is valid, never byte equality with the committed PNG.
- **Honest reading.** With 69 scored users the curves are noisy; the notes must
  say so and quote only numbers in the block. The implementer must not tune
  `λ`, the normalisation or the model to make the curve look better.
- **Training time.** `--mmr` trains the BPR model; unit tests use tiny injected
  configs. Record the wall-clock time of the full run.
- **Ruff `E,F,I,B,UP`**: fix code, no suppressions. No new dependency
  (`matplotlib>=3.11.2` is declared at `pyproject.toml:11`).

## Verified against the codebase

Re-read on `main` at `7e7d03f` (§1–§6 merged):

- `src/movie_recommender/` today: `__init__.py`, `baseline.py`, `config.py`,
  `data.py`, `explore.py`, `metrics.py`, `model.py`, `ranking.py`, `split.py`,
  `stats.py`, `train.py`; no `rerank.py` or `plots.py` yet.
- `src/movie_recommender/ranking.py:13-100` — `warm_rows`, `seen_matrix(train,
  n_users, n_items)`, `warm_items(train, n_items)`, `top_k_masked(scores, seen,
  candidate, k)` (rows are lists of item indices, best first, stable ties to the
  lower index, shorter when fewer eligible), `recommend_by_scores(scores, users,
  train, n_users, n_items, k)` (lists only), `positive_pairs`,
  `sample_negatives`.
- `src/movie_recommender/model.py:7-50` — `MatrixFactorization` with `user_emb`,
  `item_emb` (`nn.Embedding(n_items, dim)`, so `item_emb.weight` is the
  `(n_items, dim)` table of the embedding variant), biases, the `global_mean`
  buffer, `forward` and `score_items(users)` (`(U, n_items)`).
- `src/movie_recommender/train.py:27-200` — `TrainConfig`, `TrainResult`,
  `load_model(path)` (`weights_only=True`, returns `eval()`), `train_mf`, and
  `BprResult`, `bpr_loss`, `train_bpr(train, val, n_users, n_items, config,
  checkpoint_path)` (the best model is the checkpoint on disk, as for `train_mf`).
- `src/movie_recommender/metrics.py:19-175` — `recall_at_k`, `ndcg_at_k`,
  `intra_list_diversity(recommended, genres, k)` (Jaccard distance over pairs
  inside the function; there is **no** separate Jaccard helper), `popularity_share`,
  frozen `Metrics`, `relevant_by_user`, `top_decile_items`, `evaluate(...)`,
  `render_results_markdown`, `render_ranking_markdown(rows: Mapping[str,
  Metrics], k, eval_set)`.
- `src/movie_recommender/explore.py:40-50,78-200` — marker pairs `BEGIN`,
  `SPLIT_*`, `BASELINE_*`, `MF_*`, `RANK_*`; `K = 10`; `splice_block`,
  `write_block`; `split_and_val`, `baseline_block`, `mf_block`,
  `model_recommendations(model, users, train, dataset)` (eval, `no_grad`,
  `score_items`, `recommend_by_scores`), `rank_block(dataset, config, mse_path,
  bpr_path)`, and `main(argv=None, *, train_config=None, checkpoint_path=None,
  bpr_checkpoint_path=None)` with `--write` and a mutually exclusive group
  `--split` / `--baseline` / `--train` / `--rank` over an `if/elif` chain.
  `--mmr` joins the group with `MMR_BEGIN`/`MMR_END`, and `--figure PATH` is a
  separate option (default `notes/accuracy_vs_diversity.png` relative to the
  repository root; tests pass a `tmp_path`).
- `tests/architecture_check.py:8-26` — four layers: `LAYERS["pure"]` already
  lists `rerank` (and `ranking`); `LAYERS["io"]` is `data`, `train`,
  `coldstart` and **does not** list `plots`; a project import whose target is
  not in the table is a violation, so `plots` must be added to `LAYERS["io"]`
  and to `docs/architecture.md`'s `Modules (layer io)` line (line 37), and to
  the `CLAUDE.md` map, before `explore` imports it. `ALLOWED_PROJECT["io"]` is
  `{config, pure}`; `explore` (entry) may import `plots`. `matplotlib` is not in
  `FORBIDDEN_EXTERNAL` (it is for the pure layer's rule set only through the
  `os`/`pathlib`/network list), so a test must assert that `rerank.py` and
  `metrics.py` import no `matplotlib` (AC13).
- `pyproject.toml:11` — `"matplotlib>=3.11.2"` declared, never imported in
  `src/` yet; `uv.lock` pins it. No new dependency.
- `notes/results.md` — the `baseline`, `mf` and `rank` blocks, each between its
  own markers, with hand-written text; `--mmr --write notes/results.md` adds an
  `mmr` block and the figure link without touching the others.
- `tests/test_explore.py` — fixtures `block`, `split_block`, `baseline_block`,
  `mf_data`, `rank_data` (with `_rank_expected`) and the injection pattern
  (`train_config`, `checkpoint_path`, `bpr_checkpoint_path`); `tests/conftest.py`,
  `tests/fixtures.py`, `tests/test_ranking.py`, `tests/test_train.py` — the
  patterns the new tests follow (spy tests on `DataLoader`/`AdamW`, no-data
  proofs of wiring, distinct-valued fixtures).
- `pandas` 3.x, `numpy` 2.x, `torch>=2.15.0`, `matplotlib>=3.11.2` per
  `pyproject.toml` / `uv.lock`. No new dependency.

## Where this goes

- **Modules touched:** `src/movie_recommender/explore.py` (the `--mmr` and
  `--figure` options and the sweep wiring), `src/movie_recommender/metrics.py`
  (`render_mmr_markdown`), `tests/architecture_check.py` and
  `docs/architecture.md` (`plots` in the I/O layer), `README.md`, `CLAUDE.md`
  module map.
- **New modules:**
  - `src/movie_recommender/rerank.py` — pure core: normalise, similarity
    matrices, greedy MMR for one user and for a set of users.
  - `src/movie_recommender/plots.py` — I/O layer: build the trade-off figure
    and write it as a PNG.
  - `tests/test_rerank.py`, `tests/test_plots.py`, `tests/test_mmr_real.py`
    (`needs_data`); `tests/test_metrics.py` and `tests/test_explore.py` gain
    cases.
  - `notes/accuracy_vs_diversity.png` and the `mmr` block in `notes/results.md`.
- **Why there:** the re-ranking is logic over arrays with no I/O (pure core,
  principles 1, 3, 9); drawing and saving a figure is I/O, so it sits in the I/O
  layer and never in `rerank` or `metrics` (principles 1, 2); `explore` wires
  data, two trainings' worth of results and the report (entry layer, per §5).
  The distance used by `intra_list_diversity` and the similarity used by the
  penalty are the same quantity: `jaccard_similarity` is implemented once and
  `1 − similarity` is asserted equal to §4's distance by test (principle 4);
  if §4 exposes a Jaccard helper, `rerank` reuses it instead of re-deriving it
  (principle 5), recorded in Progress.
- **Budget lines:** None.

## Subtasks

Each ends with `npm run verify` green and a commit `§7: <what>`.

1. **Relevance and similarity** (B1–B3): tests first (`test_rerank.py`: AC1–AC3),
   then `normalise_scores`, `jaccard_similarity`, `cosine_similarity`.
2. **Greedy MMR** (B4–B7): tests first (AC4–AC7, including the AC5 diversity
   check against §4's `intra_list_diversity`), then `mmr_rerank` and
   `rerank_users`, with the I2–I4 code comments.
3. **The report** (B10): test first (AC8, exact string), then
   `render_mmr_markdown`.
4. **The figure** (B11): tests first (`test_plots.py`: AC9), then `plots.py`;
   register `plots` in the layer table and `docs/architecture.md` (AC13).
5. **`explore --mmr`** (B8, B9, B12): tests first (`test_explore.py`: AC10, small
   injected configs, the PNG written, mutual exclusion), then the mode and the
   sweep wiring reusing §6's helpers; README and `CLAUDE.md`.
6. **Real data and notes** (B13, B14, AC11, AC12): `tests/test_mmr_real.py`
   (`needs_data`), run once with `MOVIELENS_DIR` set to the main checkout's
   data; run the full `explore --mmr --write notes/results.md`; commit the PNG;
   write the hand-written section plainly, quoting only numbers in the block;
   record the wall-clock time in Progress.

## Tests

| Behaviour | Test that fails if the line is mutated |
| --- | --- |
| B1 | AC1: hand values; all equal gives 1.0 each; one element 1.0 |
| B2 | AC2: hand Jaccard fractions, symmetry, unit diagonal, empty union 1.0, `1 − sim` equals `intra_list_diversity` distances |
| B3 | AC3: parallel 1, orthogonal 0, hand fraction, zero vector |
| B4 greedy pick | AC4: hand-computed order at `λ = 0.5` differing from the top-3; `max` not mean/sum; tie to the earlier candidate |
| B5 `λ = 1.0` | AC4: equals the first `k` candidates even with a reordering similarity matrix; first pick at `λ < 1` is the top relevance |
| B6 errors | AC6: each `ValueError` |
| B7 users | AC7: per-user lists, per-user normalisation (scaled scores give the same list) |
| checkpoint | AC5: diversity strictly higher at `λ = 0.5` than `1.0`, non-decreasing as `λ` falls |
| B10 text | AC8: exact string, signed one-decimal recall change, `+0.0` at `λ = 1.0` |
| B11 figure | AC9: line data, annotation texts, labels, legend, `Agg` backend, PNG signature, folder created |
| B12 | AC10: markers, PNG, idempotent, other blocks untouched, mutual exclusion |
| B8–B9 real | AC11: six `λ` per similarity, `λ = 1.0` equals §6's BPR row, metrics in `[0,1]`, genre diversity rises, lists of 10 warm unseen items |
| B13–B14 | AC12: block equals generated output; PNG valid; prose checked in review |
| layering | AC13: `test_architecture` over the real tree |

Network and model calls: none.

## Validation

- `npm run verify` green.
- `npm run check:intent` PASS (or only the owed live check before the owner
  records it).
- With `MOVIELENS_DIR` set to the real data: `uv run pytest -q` passes with the
  `needs_data` tests running.
- Live check (owed: `explore.py` gains a mode and the chart is a visual output).
  Owner steps, from the main checkout after merge (or the worktree with
  `MOVIELENS_DIR`): `uv run python -m movie_recommender.explore --mmr`, open
  `notes/accuracy_vs_diversity.png`, compare the printed block with the `mmr`
  block in `notes/results.md`, rerun and see the same numbers. You should see
  two curves (genre and embedding), six markers each from `λ = 1.0` to `0.5`
  labelled with coverage and `λ`, recall falling and diversity rising as `λ`
  falls, and a hand-written reading that matches the table.

## Assumptions I made

- `rerank_users` takes already-built candidate lists and scores, so the pure
  module never needs the model or the dataset.
- The embedding variant uses the BPR model's item embedding table through
  whatever attribute §5's `MatrixFactorization` exposes; if the name differs
  from the spec's reading, the implementer follows the code.
- `--figure` defaults to `notes/accuracy_vs_diversity.png` relative to the
  repository root; tests pass a `tmp_path` instead.
- The §4, §5 and §6 code was re-read on `main` (see above); no further revision
  is expected before the implementer starts.
- Lessons from the §3–§6 reviews apply and are part of the test contract: every
  wiring line in `explore.py` (the `k = 50` candidate cut-off, `K = 10` for the
  final lists, the λ sweep values, the figure path default, the marker pair,
  the catalogue size passed to `evaluate`) needs a **no-data** test that fails
  when it is mutated; fixtures must have distinct values so a swapped argument
  changes an outcome; comments must not make claims the tests cannot prove.

## Progress

<!-- The implementer appends here, one entry per phase: date, commits, what
shipped, test counts, anything that diverged from the plan. Nothing above
this line is the implementer's to edit. -->

### 2026-11-30: subtasks 1-6 (implementer)

Commits: d471195 (rerank.py), 267925a (render_mmr_markdown), de873e0 (plots.py, `plots`
registered in the io layer), bd67f20 (explore --mmr), and a final commit with the real run,
notes, PNG, `tests/test_mmr_real.py`, README and this entry.

Shipped: `rerank.py` (`normalise_scores`, `jaccard_similarity`, `cosine_similarity`,
`mmr_rerank`, `rerank_users`); `render_mmr_markdown` in `metrics.py`; `plots.py`
(`plot_tradeoff`, `save_figure`); `explore --mmr [--figure PATH]` (`mmr_rows`, `mmr_block`,
`CANDIDATES = 50`, `LAMBDAS`, `MMR_BEGIN/END`); `plots` added to `LAYERS["io"]`, to
`docs/architecture.md` and to the `CLAUDE.md` map; the `mmr` block, the figure link and the
hand-written reading in `notes/results.md`; `notes/accuracy_vs_diversity.png`.

Tests: 31 in `test_rerank.py`, 3 in `test_metrics.py` (new), 9 in `test_plots.py`, 12 in
`test_explore_mmr.py`, 2 in `test_architecture.py`, 1 in `test_config.py`, 5 `needs_data` in
`test_mmr_real.py`. `npm run verify` without data: all green; with `MOVIELENS_DIR` set to the
main checkout's data: 352 passed, 0 skipped. Full `explore --mmr` run: about 17 s wall clock.

Divergences from the plan:
- The block header says `lambda`, not the Greek letter: on this Windows console `print` of
  the block with the letter raises `UnicodeEncodeError` (cp1252). The figure annotations keep the
  Greek letter (no console involved).
- `config.figure_path()` added (the default PNG path), because no module other than
  `config` may hard-code a path; `test_config.py` covers it.
- `plots.py` builds a bare `Figure` with an Agg canvas and never imports `pyplot`, so there is
  no global state and nothing to close; "forces Agg" is the canvas, tested by type.
- `--figure` without `--mmr` is a parser error (not in the plan).
- `tests/test_explore_mmr.py` is a new file (the plan said `test_explore.py` gains cases) so
  the existing `test_explore.py` stays unchanged; it imports `_rich_ratings` from it.
- The `test_architecture.py` check that `rerank` and `metrics` import no matplotlib is
  new there (AC13).
- Observed on the real data: the genre curve costs under 1.2 points of Recall@10 for
  diversity 0.7934 to 0.8875; the embedding curve leaves genre diversity unchanged and its
  Recall@10 rises (+1.1 points at lambda 0.5). Reported as it came out, not tuned. In the figure
  four labels overlap near (0.793, 0.0874): genre 1.0 and embedding 1.0, 0.9 and 0.8 (the
  embedding coverage labels 12.4%, 12.7% and 13.0% are illegible).

### 2026-11-30: review round 1 rework (implementer)

Tests only, plus README and this entry: `test_invalid_arguments_raise` now matches the
function's own messages and adds a length-1 `scores` case; `test_normalise_rejects_empty_and_2d`
added; two wrong test comments fixed; README documents `--figure PATH`. No source change.

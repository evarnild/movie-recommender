<!-- generated-by: movie-recommender/build-plan@0.3.0 -->
# §8 plan — Step 7 (optional): cold start from text embeddings

Intent: [intent.md](intent.md) · Spec: [spec.md](spec.md)

Approved before any code exists. If the plan turns out wrong mid-execution,
stop, fix the plan, and re-approve — don't push through.

## Goal

Add a pure `newitems.py` (item texts, the seeded choice of 50 new items, the
hold-out task, mean-cosine ranking, the random baseline, evaluation and the
Markdown block), an I/O `coldstart.py` that loads a multilingual
sentence-embedding model on demand, the optional extra `coldstart` in
`pyproject.toml`, and `explore --coldstart`; then run it once with the real
model and write the block and its honest reading into `notes/results.md`. This
is every outcome bullet of the intent and B1–B14 of the spec.

## Risks

- **§4, §5 and §6 merged (re-read 2026-11-30 on `main` at `7e7d03f`).** The
  items below were re-read there as code, replacing the earlier citations from
  their specs and plans.
- **§7 merged (`fc22def`); re-read 2026-11-30 on `main` at `79cb7ad`.** The
  overlap with §7 is resolved by order: §8 is built on the merged `explore.py`,
  layer table, README and notes. Items below marked "(re-read after §7)" were
  checked again there. §10 (MRR) is a separate intent that adds a field to
  `Metrics` and a column to three tables; it does not touch `recall_at_k`,
  `ndcg_at_k` or `explore.py`'s mode group, so §8 does not depend on it. If both
  are built at once, they meet only in `README.md` and `notes/results.md`, and the
  second to merge is rebased by the coordinator.
- **The dependency is the main risk.** `sentence-transformers` brings a large
  tree on top of `torch` (it requires `transformers`, `huggingface_hub`,
  `scikit-learn`, `scipy`, `Pillow` and more) and the model downloads a few
  hundred megabytes. Mitigations: it is an **optional extra** (default install,
  `uv sync` and `npm run verify` are unaffected); it is imported only inside
  `load_sentence_embedder`; no test imports it or touches the network; the lock
  file change is reviewed by the owner (Reviewed tier). The implementer
  measures and records the install weight (`uv sync --extra coldstart` before
  and after: number of added packages and disk size) in Progress, and the
  `plan.md` line below says why.
- **A fake embedder that proves nothing.** AC6, AC9 use hand-made embeddings
  where mean, max and sum give different rankings, and targets-nearest vs
  targets-farthest embeddings, so the ranking direction is pinned (a sign
  error flips AC9).
- **Leakage and honesty.** Profile and targets come from `train` only; the
  validation and test periods are never read; the new items' ratings are never
  in the profile; nothing is tuned. The notes say the hold-out is inside the
  train period and not time-forward (spec I2), that the model sees titles and
  genres only, and quote the counts from the block.
- **Random baseline noise.** 100 draws per user with a fixed seed; the test
  checks the analytic expectation within a tolerance that is wide enough not to
  flake, and reproducibility for a seed.
- **The real run depends on the network and a model download.** It cannot be in
  the suite; the committed block is checked only for shape and consistent counts
  (AC14), and the owner's live check reproduces it. If the real run differs from
  the committed block across machines (library versions), the implementer says
  so in Progress.
- **Lockfile churn.** `uv lock` for an extra adds many entries; confirm that
  the base resolution (`torch`, `numpy`, `pandas`, `matplotlib`, `pytest`,
  `ruff`) is unchanged: record `uv tree` before and after for the base set.
- **Ruff `E,F,I,B,UP`**: fix code, no suppressions.

## Verified against the codebase

Re-read on `main` at `79cb7ad` (§1–§7 merged):

- `pyproject.toml:10-15` — `dependencies = ["matplotlib>=3.11.2",
  "numpy>=2.5.5", "pandas>=3.1.1", "torch>=2.15.0"]`; no
  `[project.optional-dependencies]` table; `[dependency-groups] dev = ["pytest",
  "ruff"]`; no `sentence-transformers` anywhere in `pyproject.toml` or
  `uv.lock`.
- `src/movie_recommender/` today: `__init__.py`, `baseline.py`, `config.py`,
  `data.py`, `explore.py`, `metrics.py`, `model.py`, `ranking.py`, `split.py`,
  `stats.py`, `train.py` and, from §7, `plots.py` and `rerank.py`; no
  `coldstart.py` and no `newitems.py`.
- `src/movie_recommender/metrics.py:19-40` — `recall_at_k(recommended,
  relevant, k)` and `ndcg_at_k(recommended, relevant, k)` (per-list, 1-based
  rank discount, `|relevant|` denominator): `newitems.py` reuses them, not copies.
- `src/movie_recommender/split.py:65` — `RELEVANT_MIN_RATING = 4` (imported by
  `newitems.py`; one home); `Split.train` frame columns `user_idx`, `item_idx`,
  `rating`, `timestamp`.
- `src/movie_recommender/data.py:21-38` — `Dataset` with `items` (columns
  `item_id`, `title`, `release_date`), `genre_names`, `genres` (`(n_items, 19)`
  `uint8`), `n_items`: the pieces `item_texts` consumes.
- `src/movie_recommender/ranking.py` — `seen_matrix`, `warm_items` and friends
  exist; `newitems.py` does not need them (it ranks only the 50 new items) and
  must not import `ranking` unless it actually reuses something (principle 5).
- `src/movie_recommender/explore.py` (re-read after §7) — marker pairs through
  `RANK_*` and `MMR_BEGIN`/`MMR_END` (lines 52-61), `K = 10`, `splice_block`/
  `write_block`, `split_and_val`, the block builders (`baseline_block`, `mf_block`,
  `rank_block`, and the §7 `mmr_rows`/`mmr_block`) and `main(argv=None, *,
  train_config=None, checkpoint_path=None, bpr_checkpoint_path=None)` (line 201)
  with `--write`, a mutually exclusive group `--split` / `--baseline` / `--train` /
  `--rank` / `--mmr` over an `if/elif` chain (lines 241-268), and a separate
  `--figure PATH` option that is a parser error without `--mmr` (line 237).
  `--coldstart` joins the group with `COLDSTART_BEGIN`/`COLDSTART_END`, and `main`
  gains a keyword-only `embedder` (a callable) so tests never import the library.
  `tests/test_explore_mmr.py` (§7's separate file, importing `_rich_ratings` from
  `test_explore`) is the pattern for a mode's own wiring tests.
- `tests/architecture_check.py:8-26` and `docs/architecture.md:35-38` (re-read after
  §7) — four layers: `pure` is `split, metrics, baseline, rerank, model, stats,
  ranking`; `io` is `data, train, coldstart, plots`; `entry` is `explore`.
  `coldstart` is already in `LAYERS["io"]` and in the `Modules (layer io)` line;
  `newitems` is not in any layer: this plan adds it to `LAYERS["pure"]` and the
  pure line, and to the `CLAUDE.md` map (layer 2 and layer 3 lines near
  `CLAUDE.md:161-163`), **before** `explore` imports it (a project import whose
  target is not in the table is a violation). `FORBIDDEN_EXTERNAL` already lists
  `sentence_transformers` and `huggingface_hub` for the pure layer.
- `REVIEW-POLICY.md` — `coldstart.py` is a named live-check path and Reviewed by
  meaning (network).
- `tests/test_explore.py` (the `block`, `split_block`, `baseline_block`,
  `mf_data`, `rank_data` fixtures and the injection pattern), `tests/conftest.py`,
  `tests/fixtures.py`, `tests/test_ranking.py` and `tests/test_train.py` — the
  patterns the new tests follow (spy tests, distinct-valued fixtures, no-data
  proofs of wiring).
- `pandas` 3.x, `numpy` 2.x, `torch>=2.15.0` per `pyproject.toml` / `uv.lock`.
  The one new dependency is the optional extra `coldstart =
  ["sentence-transformers>=…"]` (a version range chosen by the implementer at the
  lock step and recorded).

## Where this goes

- **Modules touched:** `pyproject.toml` and `uv.lock` (the optional extra),
  `src/movie_recommender/explore.py` (the `--coldstart` mode and its keyword
  injection of an embedder), `tests/architecture_check.py` and
  `docs/architecture.md` (`newitems` in the pure layer), `README.md`
  (command block and the optional-extra install line), `CLAUDE.md` module map.
- **New modules:**
  - `src/movie_recommender/newitems.py` — pure core: item texts, the new-item
    choice, the hold-out task, mean-cosine ranking, the random baseline,
    evaluation and the Markdown block.
  - `src/movie_recommender/coldstart.py` — I/O layer: `ColdStartUnavailable`,
    `DEFAULT_MODEL` and `load_sentence_embedder` (lazy import).
  - `tests/test_newitems.py`, `tests/test_coldstart.py`,
    `tests/test_coldstart_real.py` (`needs_data`, fake embedder);
    `tests/test_explore.py` gains cases.
- **Why there:** every piece of experiment logic is arrays and frames with no
  I/O, so it goes in the pure core (principles 1, 3, 9); loading a model is a
  download and a library import, so it is the I/O layer's job (principle 2) and
  is isolated so that nothing else imports the heavy dependency (principle 7);
  `explore` wires them (entry layer). Per-list ranking metrics are reused from
  §4, not rewritten (principle 5).
- **Budget lines:** None.

## Subtasks

Each ends with `npm run verify` green and a commit `§8: <what>`.

1. **Texts and the new-item task** (B1–B5): tests first
   (`test_newitems.py`: AC1–AC5), then `item_text`, `item_texts`,
   `choose_new_items`, `new_item_task`, `mask_new_items`; register `newitems` in
   the layer table and `docs/architecture.md`.
2. **Ranking and evaluation** (B6–B9, B12): tests first (AC6–AC9, AC11), then
   `rank_new_items`, `embed_items`, `random_baseline`, `evaluate_new_items`,
   `ColdStartResult`, `render_coldstart_markdown`.
3. **The model loader and the extra** (B10, B11): tests first
   (`test_coldstart.py`: AC10), then `coldstart.py`, then the optional extra in
   `pyproject.toml` and the lock update (`uv lock`); record the dependency
   weight and the unchanged base resolution in Progress.
4. **`explore --coldstart`** (B13): tests first (`test_explore.py`: AC12, a
   fake embedder injected through a keyword parameter, the unavailable path with
   exit status 2), then the mode with the `<!-- coldstart:begin/end -->`
   markers; README (command and optional-extra install line) and `CLAUDE.md`.
5. **Real data (fake embedder) and notes** (B14, AC13, AC14):
   `tests/test_coldstart_real.py` (`needs_data`), run once with
   `MOVIELENS_DIR` set to the main checkout's data; then **the one real run**:
   `uv sync --extra coldstart`, `uv run python -m movie_recommender.explore
   --coldstart --write notes/results.md` (needs the network once, downloads the
   model); write the hand-written section plainly, quoting only numbers in the
   block; record the wall-clock time, the model download size seen, and the
   library versions in Progress. If the run cannot reach the network, the
   implementer stops and reports instead of writing a block from a fake
   embedder.

## Tests

| Behaviour | Test that fails if the line is mutated |
| --- | --- |
| B1 text | AC1: title then genres in order; `unknown` rule (alone vs with others); no flag |
| B2 order | AC2: texts in `item_idx` order |
| B3 choice | AC3: exactly `n_new` sorted distinct; only items with ≥ `min_ratings` (one fewer never chosen); seed reproducible, other seed differs; too few raises |
| B4 task | AC4: profile excludes new items and ratings below 4; targets are new items rated ≥ 4; users below `min_profile` or without targets not evaluated; the three counts |
| B5 mask | AC5: exactly the new items' rows removed |
| B6 ranking | AC6: hand mean-cosine order; tie to lower index; zero vector 0; mean not max or sum |
| B7 embed | AC7: shape and dtype; wrong shape raises |
| B8 random | AC8: analytic expectation within tolerance, reproducible, evaluated users only |
| B9 evaluation | AC9: nearest-targets embeddings beat random, farthest-targets lose; counts |
| B10, B11 | AC10: unimportable library → `ColdStartUnavailable` with the extra's name; importing `coldstart` never imports the library; `pyproject.toml` has the extra and the base list lacks it |
| B12 text | AC11: exact string |
| B13 | AC12: markers, idempotent, other blocks untouched, mutual exclusion, unavailable path exits 2 and writes nothing |
| real data | AC13: 50 new items, non-zero evaluated users, targets are new items rated ≥ 4 in train, no profile item is new |
| B14 | AC14: committed block shape and counts consistent |
| layering | AC15: `test_architecture` over the real tree |

Network and model calls: none in the suite (the real run is the live check and
one documented implementer run).

## Validation

- `npm run verify` green (without the extra installed).
- `npm run check:intent` PASS (or only the owed live check before the owner
  records it).
- With `MOVIELENS_DIR` set to the real data: `uv run pytest -q` passes with the
  `needs_data` tests running.
- Live check (owed: `coldstart.py` is a named runtime path; network). Owner
  steps, from the main checkout after merge: `uv sync --extra coldstart`
  (downloads the dependency tree), then `uv run python -m
  movie_recommender.explore --coldstart` (downloads the model the first time,
  a few hundred megabytes); compare the printed block with the `coldstart`
  block in `notes/results.md`; run it once more without the extra installed
  (`uv sync` without `--extra`) and see the "install the extra" message, exit
  status 2, and `git status` clean. You should see two rows (text embeddings,
  random) with Recall@10 and NDCG@10 for the same evaluated users, and a
  hand-written section that matches them.

## Assumptions I made

- **Why the new dependency (`sentence-transformers`, optional extra):** the
  brief asks for multilingual sentence embeddings of item text, and this
  library is the standard way to run `paraphrase-multilingual-MiniLM-L12-v2`
  without writing the model's pooling and tokenisation by hand; the `transformers`
  stack it needs is the cost. It is optional so that nothing else pays for it,
  and pinned by `uv.lock` (principle 7).
- `main` gets a keyword-only parameter for an embedder (as `--train` gets its
  config injection); the command line has no flag for the model name.
- If the real model download is impossible in the implementer's environment,
  the work stops at subtask 5 and is reported; nothing is faked into
  `notes/results.md`.
- The §4 to §7 code was re-read on `main` (see above); §7's merge removed the
  overlap, and no further revision is expected before the implementer starts.
- Lessons from the §3–§6 reviews are part of the test contract: every wiring line
  in `explore.py` (`n_new = 50`, `min_ratings = 30`, `min_profile = 3`, `k = 10`,
  100 draws, the seed, the marker pair, the injected embedder) needs a **no-data**
  test that fails when it is mutated; fixtures must have distinct values so a
  swapped argument changes an outcome; comments must not claim what no test
  proves.

## Progress

<!-- The implementer appends here, one entry per phase: date, commits, what
shipped, test counts, anything that diverged from the plan. Nothing above
this line is the implementer's to edit. -->

<!-- generated-by: movie-recommender/spec@0.3.0 -->
# §8 spec — Step 7 (optional): cold start from text embeddings

Accepted intent: [intent.md](intent.md)

Written against `main` at `65b4828`. §4, §5 and §6 (`blocked_by: 6`, which
itself waits on §5 and §4) are **not merged**: this spec relies on §4's
`recall_at_k`/`ndcg_at_k`, §3's `Split`, §5's entry layer and `explore` mode
group, and §6's `explore --rank` pattern (`intents/4-…/spec.md` B1, B2;
`intents/3-…/spec.md` B1; `intents/5-…/spec.md` B13). If their reviews change
any of them, this spec needs a revision before it is built.

## Sources that apply

| Source | What it settles |
| --- | --- |
| `docs/tutor-brief.md` → Step 7 | "Cold start, content-based recommendation, multilingual sentence embeddings. MovieLens 100K has no plot descriptions, only titles, years and genres, so this step demonstrates the mechanism rather than giving strong results. Hide 50 items from training to simulate new titles. Embed 'title (year), genres' with `sentence-transformers`. A multilingual model such as `paraphrase-multilingual-MiniLM-L12-v2` matters for German content. `coldstart.py`: recommend new items by cosine similarity to the embeddings of items the user rated ≥ 4. Compare with random choice among the new items." Interview hook: "In a media library, new content arrives daily with no viewing data. Text embeddings of descriptions and metadata handle most of the cold start." |
| `intents/8-…/intent.md` → Constraints | "Adds `sentence-transformers` (heavy): the plan must justify it and its weight. The model download is the only network call and stays outside tests. Optional: may be deferred." "Tests use a fake embedder; no model download in the suite." |
| `docs/architecture.md` principles 1, 2, 7 and `REVIEW-POLICY.md` | The pure core never imports `sentence_transformers` or `huggingface_hub`; `coldstart` is the I/O layer ("downloads an embedding model"); a new dependency needs a reason, is pinned and goes in the plan. `coldstart.py` is a named live-check path and Reviewed-tier by meaning (network). |
| `intents/4-…/spec.md` B1, B2 | `recall_at_k(recommended, relevant, k)` and `ndcg_at_k` are the per-list metrics reused here. |
| `intents/3-…/spec.md` B1 | `Split.train` is the frame the experiment reads; the validation and test periods are not used. |
| `intents/5-…/spec.md` B13 | `explore` (entry layer) wires data to the I/O and pure code. |

## Behaviour

**Item texts and the new-item experiment (pure, `newitems.py`)**

- **B1.** `item_text(title, genre_names, flags)` returns the string embedded for
  one item: the title exactly as `u.item` gives it (it already ends in the year,
  for example `Toy Story (1995)`), then `", "` and the genre names whose flag is
  1, joined with `", "`, in genre order. The `unknown` genre is left out unless
  it is the item's only flag. An item with no flag gets the title alone.
- **B2.** `item_texts(items, genre_names, genres)` returns the list of B1 texts
  for every item, in `item_idx` order, from the §2 `Dataset` pieces (`items`
  frame with a `title` column, `genre_names`, the `(n_items, 19)` matrix).
- **B3.** `choose_new_items(train, n_new, min_ratings, seed)` returns a sorted
  array of `n_new` item indices drawn without replacement, with a
  `numpy.random.default_rng(seed)`, from the items that have **at least
  `min_ratings` rows in `train`** (defaults used by the command: `n_new = 50`,
  `min_ratings = 30`, `seed = 0`). Fewer eligible items than `n_new` raises
  `ValueError`.
- **B4.** `new_item_task(train, new_items, min_profile)` builds the evaluation
  from `train` only. For every user it computes:
  - the **profile**: the user's items with rating `>= RELEVANT_MIN_RATING` (from
    `split.py`) that are **not** in `new_items`;
  - the **targets**: the user's items in `new_items` with rating
    `>= RELEVANT_MIN_RATING`.
  A user is **evaluated** when the profile has at least `min_profile` items
  (the command uses 3) and the targets are not empty. It returns a frozen
  dataclass `NewItemTask` with `new_items`, `profile` and `targets`
  (`dict[int, list[int]]` keyed by evaluated `user_idx`, sorted lists), and
  counts: `n_users_evaluated`, `n_users_total`, `n_targets`.
- **B5.** `mask_new_items(train, new_items)` returns `train` without the rows of
  the new items: the frame a model would be trained on if the items were new.
  (The text-embedding method does not train on it; the function documents and
  tests the "hidden from training" rule and is what the notes' counts use.)
- **B6.** `rank_new_items(embeddings, profile, new_items)` returns, for one
  user, the `new_items` ordered best first by **mean cosine similarity** between
  the item's embedding and the embeddings of the user's profile items (§B4),
  ties broken by the lower item index. `embeddings` is the `(n_items, d)` array
  of B7. A zero vector has similarity 0 with everything.
- **B7.** `embed_items(texts, embedder)` returns the `(n_items, d)` `float32`
  array from an **embedder**: a callable `list[str] → np.ndarray` of shape
  `(len(texts), d)`. The function checks the shape and raises `ValueError` on a
  mismatch; it does not know which model produced the vectors.
- **B8.** `random_baseline(task, k, n_draws, seed)` returns the mean Recall@`k`
  and NDCG@`k` of ranking the new items **uniformly at random** for each
  evaluated user, averaged over `n_draws` independent draws per user (the
  command uses 100 draws, seed 0), with `numpy.random.default_rng(seed)`.
- **B9.** `evaluate_new_items(task, embeddings, k)` returns a frozen
  `ColdStartResult` with `recall`, `ndcg` (means over the evaluated users of
  §4's `recall_at_k` and `ndcg_at_k` on the ranking of B6), and the same two
  numbers for the random baseline (B8), plus `n_users_evaluated`,
  `n_new_items`, `n_targets`, `k`.

**The embedding model (I/O layer, `coldstart.py`)**

- **B10.** `load_sentence_embedder(model_name=DEFAULT_MODEL)` returns an
  embedder (B7) backed by `sentence_transformers.SentenceTransformer`, with
  `DEFAULT_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"`. The package is
  imported **inside** the function, not at module import. If the import fails
  it raises `ColdStartUnavailable` (a project exception) whose message says the
  optional dependency is missing and how to install it (`uv sync --extra
  coldstart`). The first call downloads the model into the library's own cache
  (outside the repository); nothing is written inside the repository.
- **B11.** `sentence-transformers` is declared as the **optional extra**
  `coldstart` in `pyproject.toml` (`[project.optional-dependencies]`), pinned by
  `uv.lock`; the default install, `uv sync` and `npm run verify` do not need
  it. No test imports `sentence_transformers` or touches the network.

**Reporting (entry layer, `explore.py`)**

- **B12.** `render_coldstart_markdown(result)` (pure, in `newitems.py`) returns
  a Markdown block: a table with two rows, `text embeddings` and
  `random (mean of N draws)`, the columns Recall@k and NDCG@k (4 decimals), and
  a line with the number of evaluated users, new items and targets, and the
  model name when given.
- **B13.** `python -m movie_recommender.explore --coldstart` loads the dataset,
  takes `Split.train` (§3), chooses the 50 new items (B3), builds the task
  (B4), embeds all items with `load_sentence_embedder()` (B10), evaluates at
  `k = 10` (B9) and prints the B12 block. With `--write <path>` it writes the
  block between `<!-- coldstart:begin -->` and `<!-- coldstart:end -->`. If
  `ColdStartUnavailable` is raised the command prints its message to standard
  error and exits with status 2, writing nothing. `--coldstart` is mutually
  exclusive with the other modes. The validation and test periods are never
  read.
- **B14.** `notes/results.md` gets the generated `coldstart` block and a
  hand-written section that says plainly whether text embeddings beat random,
  by how much, that the experiment demonstrates the mechanism on titles and
  genres only (no plots or descriptions), that the evaluation uses a small
  number of users and items (counts from the block), and the interview point
  about new content arriving without viewing data. It quotes only numbers in
  the block.

## Interpretations

- **I1.** "Which 50 items": a **seeded random draw among items with at least 30
  train ratings** (B3), not the most popular ones. A random draw is the neutral
  choice for a cold-start simulation; the floor of 30 ratings keeps each new
  item with enough positives to be a plausible target. Popular items would make
  the task easy. **This is a point for the owner to confirm at the spec
  stop.**
- **I2.** The protocol is a **hold-out inside the train period**: the new
  items' ratings are removed from the user's profile and become the targets
  (B4). It is not time-forward (the targets are as old as the profile). This is
  deliberate: the validation and test periods hold too few ratings on 50 items
  to evaluate, and the brief says the step demonstrates the mechanism. The notes
  say so.
- **I3.** The recommendation is **mean cosine similarity to the profile**
  (rather than max or a learned model), the simplest reading of "cosine
  similarity to the embeddings of items the user rated ≥ 4".
- **I4.** Only the 50 new items are ranked (the candidate set is the new
  items), and `k = 10` of 50. A random ranking therefore has an expected
  Recall@10 well above zero for a user with several targets; this is why the
  comparison is against the random row, not against zero.
- **I5.** `item_text` follows the brief's "title (year), genres": MovieLens
  titles already end in `(year)`, so the title is used as given instead of
  appending the release date again.
- **I6.** The embedding model is an I/O concern (download, cache, torch), so it
  lives in `coldstart.py` and the pure experiment logic in a new pure module
  `newitems.py`; the layer table gains `newitems` (pure). The entry layer
  (`explore`) wires them.
- **I7.** The extra is optional because the library pulls in a large dependency
  tree (it brings `transformers`, `huggingface_hub`, `scikit-learn`, `scipy`
  and others on top of the `torch` already installed) and the model itself is a
  download of a few hundred megabytes. The plan records the measured install
  weight. **The owner confirms the optional-extra choice at the spec stop.**

## Acceptance criteria

- **AC1** (B1): `item_text` on hand-made inputs: title plus genres in order; the
  `unknown` flag alone gives `title, unknown`; `unknown` with another flag is
  dropped; no flag gives the title alone. Test: `tests/test_newitems.py`.
- **AC2** (B2): `item_texts` returns one text per item in `item_idx` order from
  the fixture pieces. Test: `tests/test_newitems.py`.
- **AC3** (B3): `choose_new_items` returns exactly `n_new` sorted distinct
  indices, only from items with at least `min_ratings` train rows (an item with
  one fewer is never chosen over many seeds), is reproducible for a seed and
  differs for another, and raises when too few items qualify. Test:
  `tests/test_newitems.py`.
- **AC4** (B4): on a hand-built fixture: the profile excludes new items and
  ratings below 4, the targets are new items rated ≥ 4, a user with a profile
  of `min_profile - 1` or without targets is not evaluated, and the three
  counts match. Test: `tests/test_newitems.py`.
- **AC5** (B5): `mask_new_items` removes exactly the rows of the new items and no
  others. Test: `tests/test_newitems.py`.
- **AC6** (B6): with hand-made 2-d embeddings, the ranking equals the hand
  computed mean-cosine order; ties go to the lower index; a zero vector scores 0;
  the mean (not the max or the sum) is used (a fixture where they disagree).
  Test: `tests/test_newitems.py`.
- **AC7** (B7): `embed_items` with a fake embedder returns the right shape and
  dtype and raises `ValueError` on a wrong shape. Test:
  `tests/test_newitems.py`.
- **AC8** (B8): `random_baseline` on a task with a known number of targets gives
  the analytic expectation within a tolerance over many draws (for a user with
  one target among 10 new items and `k = 5`, Recall near 0.5), is reproducible
  for a seed, and uses the evaluated users only. Test:
  `tests/test_newitems.py`.
- **AC9** (B9): `evaluate_new_items` with embeddings built so that targets are
  the nearest items to the profile gives recall and NDCG above the random row,
  and with adversarial embeddings (targets farthest) below it; the counts are
  right. Test: `tests/test_newitems.py`.
- **AC10** (B10, B11): with `sentence_transformers` made unimportable (monkeypatch
  `sys.modules`), `load_sentence_embedder()` raises `ColdStartUnavailable`
  whose message names the extra; importing `coldstart` never imports
  `sentence_transformers`; `pyproject.toml` declares the extra and the base
  dependencies do not list the library. Test: `tests/test_coldstart.py`.
- **AC11** (B12): `render_coldstart_markdown` on a fixed result gives the
  expected block (exact string). Test: `tests/test_newitems.py`.
- **AC12** (B13): `explore --coldstart --write` on a fixture directory with an
  injected fake embedder (a keyword parameter of `main`) writes the markers,
  keeps outside text on a second run, never touches other markers, is mutually
  exclusive with the other modes; with the embedder missing (the unavailable
  path) it exits 2, prints the message to standard error and writes nothing.
  Test: `tests/test_explore.py`.
- **AC13** (real data with a fake embedder, `needs_data`, B3, B4): with the real
  files and a deterministic fake embedder, 50 new items are chosen, the task
  evaluates a non-zero number of users, every target is a new item rated ≥ 4 by
  that user in train, and no profile item is a new item. Test:
  `tests/test_coldstart_real.py`. (The real model is **not** used in the suite.)
- **AC14** (B14): the real model is not in the suite, so the committed block
  cannot be regenerated by a test. A `needs_data` test checks that the
  committed `coldstart` block in `notes/results.md` has the expected shape (two
  rows, the counts line, every number in `[0, 1]`, the counts consistent with
  `choose_new_items` and `new_item_task` on the real data and a fake embedder:
  50 new items and the same evaluated-user and target counts). The hand-written
  section is checked in review (pass 6: every number it quotes is in the
  block), and the owner's live check reproduces the block with the real model.
  Test: `tests/test_coldstart_real.py`.
- **AC15** (layering): `newitems` is accepted as pure core (no
  `sentence_transformers`, no `huggingface_hub`), `coldstart` as I/O. Test:
  `tests/test_architecture.py`.

## Non-functional

- **Boundaries:** `newitems.py` (pure) holds all experiment logic;
  `coldstart.py` (I/O) holds only the model loading; `explore` wires them.
- **Data:** only aggregate numbers are written to `notes/`; item texts are movie
  titles and genres from MovieLens, not personal data. The model is downloaded
  from a public hub into the library's cache, outside the repository.
- **Model use:** `paraphrase-multilingual-MiniLM-L12-v2`, CPU, 50 candidates and
  1,682 item texts embedded once; no API key. Behaviour when the model is
  unavailable: the explicit `ColdStartUnavailable` message and exit status 2.
- **Autonomy:** the implementer adds `newitems.py`, `coldstart.py`, the optional
  extra and the lock update, the `--coldstart` mode, tests and notes. The only
  new dependency is the optional extra.

## Out of scope

- Using the learned MF model, hybrid scoring, fine-tuning the embeddings,
  other embedding models, plots or descriptions beyond title and genres.
- Time-forward cold-start evaluation, per-genre breakdowns, significance
  tests.
- A model cache inside the repository, an API-based embedder.

## Assumptions I made

- The default `n_new = 50`, `min_ratings = 30`, `min_profile = 3`, `k = 10`,
  100 random draws and `seed = 0` are fixed constants of the command, not
  command-line options.
- The live check needs a network connection once (model download) and the extra
  installed; it is owed because `coldstart.py` is a named live-check path.
  Steps: `uv sync --extra coldstart`, then `uv run python -m
  movie_recommender.explore --coldstart`, compare with `notes/results.md`.
- The review tier is Reviewed by meaning (the code reaches the network), so the
  owner reads the diff, including the `pyproject.toml` and `uv.lock` change.
- §6 must be merged before this is built (`blocked_by: 6`, already recorded).

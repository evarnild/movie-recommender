<!-- generated-by: movie-recommender/spec@0.3.0 -->
# §4 spec — Step 3: evaluation metrics and popularity baseline

Accepted intent: [intent.md](intent.md)

Written against `main` at `d5f5959`. §3 (`blocked_by`) is **not merged** and
its implementer is running: this spec relies on §3's `Split`, `EvalSet` and
the `--split` mode of `explore.py`
(`intents/3-time-split/spec.md` B1, B7, B8, B10). If §3's review changes
any of them, this spec needs a revision before it is built.

## Sources that apply

| Source | What it settles |
| --- | --- |
| `docs/tutor-brief.md` → Step 3 | "`recall_at_k`; `ndcg_at_k`; catalogue `coverage`: the share of items appearing in any user's top-k; `intra_list_diversity`: the mean pairwise distance within a list, using Jaccard distance on genre vectors; `popularity_bias`: the mean train popularity of recommended items, or the share of top-k items from the 10% most popular" — each "with a small pytest test on a toy example computed by hand". "`baseline.py`: recommend the most popular train items the user hasn't seen." Checkpoint: "a results table for the popularity baseline on validation at k = 10, saved in `notes/results.md`." Concepts: "top-N evaluation; excluding already-seen items; why build the metrics first." |
| `docs/tutor-brief.md` → Rules, point 7 | "never tune on the test set". |
| `intents/3-time-split/spec.md` B7, B8 | `EvalSet.relevant` (columns `user_idx`, `item_idx`; ratings ≥ 4, user and item present in train) and `EvalSet.users` (sorted `user_idx` array) are what the metrics score against; the counts say how many users were dropped. |
| `intents/2-load-explore-data/spec.md` B5, B10 | `Dataset.genres` is `(n_items, 19)` `uint8`; `summarize` ranks the top decile of the catalogue by rating count with ties broken by lower `item_idx` (`ceil(0.10 × n_items)` items). |
| `docs/architecture.md` principles 1, 2 and Recorded exceptions | `metrics` and `baseline` are pure core. `explore` (io) may import `data` by the one recorded exception; any other io→io import needs a new exception. |
| `intents/4-…/intent.md` → Constraints | Synthetic fixtures only; no new dependency; "the baseline is reported on validation". |

## Behaviour

**Per-list metrics (pure, `metrics.py`)**

A *recommendation list* is a sequence of distinct `item_idx`, best first. `k`
is a positive integer. Only the first `k` entries of a list count; a shorter
list is scored as it is (no padding).

- **B1.** `recall_at_k(recommended, relevant, k)` returns
  `|top-k ∩ relevant| / |relevant|`. `relevant` is a non-empty collection of
  `item_idx`; an empty one raises `ValueError`.
- **B2.** `ndcg_at_k(recommended, relevant, k)` returns `DCG / IDCG` with
  binary gains: `DCG = Σ over hits at 1-based rank r of 1 / log2(r + 1)`;
  `IDCG` is the DCG of a perfect list, i.e. `Σ_{r=1..min(k, |relevant|)} 1 /
  log2(r + 1)`. An empty `relevant` raises `ValueError`.
- **B3.** `intra_list_diversity(recommended, genres, k)` returns the mean
  Jaccard **distance** over all unordered pairs of the first `k` items:
  `1 − |A ∩ B| / |A ∪ B|`, with `A` and `B` the sets of genres flagged in
  `genres[item]` (a row of 0/1). A pair whose union is empty has distance 0.
  A list of fewer than two items has diversity 0.0.
- **B4.** `popularity_share(recommended, popular, k)` returns the fraction of
  the first `k` slots filled by an item in `popular` (a set of `item_idx`).
  A list with no items returns 0.0.

**Aggregates (pure, `metrics.py`)**

A *recommendation set* is a mapping `user_idx → recommendation list`.

- **B5.** `evaluate(recommendations, relevant_by_user, genres, popular,
  n_items, k)` returns a frozen dataclass `Metrics` with
  `recall`, `ndcg`, `coverage`, `diversity`, `popularity` (floats) and
  `n_users` (int):
  - `recall`, `ndcg`, `diversity`, `popularity`: the **mean over the users**
    of the recommendation set of B1, B2, B3, B4;
  - `coverage`: the number of distinct items in the union of all users'
    top-`k` lists, divided by `n_items` (the whole catalogue, not only train
    items);
  - `relevant_by_user` maps each user to the user's relevant `item_idx`
    collection. Every user of the recommendation set must be in it, else
    `ValueError`; an empty recommendation set raises `ValueError`.
- **B6.** `relevant_by_user(relevant)` converts the `EvalSet.relevant`
  dataframe to the mapping of B5, with sets of Python ints.
- **B7.** `top_decile_items(train, n_items)` returns the set of the
  `ceil(0.10 × n_items)` item indices with the most rows in `train`, ties
  broken by the lower `item_idx` (integer arithmetic for the ceil), so that
  `popular` has the same definition as §2's top decile.

**Baseline (pure, `baseline.py`)**

- **B8.** `popularity_ranking(train, n_items)` returns an array of all
  `n_items` item indices, ordered by number of `train` rows, most first, ties
  broken by the lower `item_idx`; items with no rating come last, in index
  order.
- **B9.** `recommend_popular(train, users, k, n_items)` returns a recommendation
  set: for each `user_idx` in `users`, the first `k` items of
  `popularity_ranking` that the user has **no** row for in `train`. A user
  with fewer than `k` unseen items gets all of them. A user absent from `train`
  has seen nothing.

**Reporting (I/O, `explore.py`)**

- **B10.** `render_results_markdown(metrics, k, eval_set)` (pure, in
  `metrics.py`) returns a Markdown block: a table with one row, the popularity
  baseline, and the columns Recall@k, NDCG@k, Coverage, Diversity (genre
  Jaccard), Popularity (share of slots from the top decile), plus the
  number of evaluated users and the number of users dropped for being absent
  from train (§3 `EvalSet.n_users_cold`). Percent and decimals: the metrics
  as fractions with 4 decimals.
- **B11.** `python -m movie_recommender.explore --baseline` loads the
  dataset, splits it (§3), builds the validation `EvalSet`, recommends with
  `recommend_popular`, evaluates at `k = 10` and prints the B10 block. With
  `--write <path>` it writes the block between the markers
  `<!-- baseline:begin -->` and `<!-- baseline:end -->` (the marker writer of
  §2/§3, parameterised). It uses the **validation** period and never reads
  the test period's rows for evaluation.
- **B12.** `notes/results.md` is committed: the generated block, plus a short
  hand-written paragraph that says what the numbers mean for the later
  comparisons and quotes only numbers present in the block. It states that the
  baseline is evaluated on validation only.

## Interpretations

- **I1.** "Recall@k" divides by the number of relevant items (the brief gives
  no denominator). The alternative `min(k, |relevant|)` ("R-recall") is not
  used: with k = 10 most users have more than 10 positives, and that
  denominator would cap the scores differently from the usual definition.
  Code comment at `recall_at_k`.
- **I2.** NDCG uses binary relevance with the `1 / log2(rank + 1)` discount;
  the ideal list holds `min(k, |relevant|)` hits. Code comment at `ndcg_at_k`.
- **I3.** `coverage` is computed over the evaluated users' lists only (the
  users in the recommendation set), and divides by the catalogue size
  (`n_items`, 1,682), not by the items present in train: the brief says "the
  share of items appearing in any user's top-k". Code comment at `evaluate`.
- **I4.** `popularity_bias` is the **share of top-k slots held by top-decile
  items**, the brief's second option, because it is directly interpretable
  as "how much of the page is the head of the catalogue", and it reuses the
  top-decile definition of §2. "The 10% most popular" is of the catalogue
  (`ceil(0.10 × n_items)` items) by train rating count, not by validation
  counts. Code comment at `top_decile_items`.
- **I5.** "Pairwise distance within a list" is the mean over unordered pairs of
  the first `k` items; a pair of items whose genre sets are both empty has
  distance 0 (identical); lists under two items score 0.0. Code comment at
  `intra_list_diversity`.
- **I6.** Seen items are those the user rated **in train**. A user's
  validation ratings are not masked (they are the answers). This is the same
  masking rule steps 5 and 6 will use.
- **I7.** The command that produces `notes/results.md` is `explore
  --baseline`, extending the existing entry point, so that no new module
  needs the `explore (io) → data (io)` exception that `docs/architecture.md`
  records. A separate `evaluate` module would be a second exception, which
  principle 12 reserves for the owner. **This is a point for the owner to
  confirm at the spec stop.**

## Acceptance criteria

- **AC1** (B1): a hand-computed list gives the expected recall (for example
  top-3 `[5, 2, 9]`, relevant `{2, 9, 7, 8}`, k = 3 → 2/4 = 0.5); k larger and
  smaller than the list length; an empty relevant set raises. Test:
  `tests/test_metrics.py`.
- **AC2** (B2): hand-computed NDCG (for example hits at ranks 1 and 3 with
  four relevant items and k = 3: DCG `1 + 0.5`, IDCG `1 + 1/log2(3) + 0.5`),
  asserted with `pytest.approx` at 6 decimals; a perfect list gives 1.0;
  no hit gives 0.0; a hit at rank 1 scores higher than the same hit at rank 2.
  Test: `tests/test_metrics.py`.
- **AC3** (B3): Jaccard on a fixture of 4 items with hand-written genre rows:
  identical genres give 0, disjoint give 1, a partial overlap gives the
  hand-computed fraction; the mean over pairs equals the hand value for a
  list of 3; an item with no genre flags pairs at distance 0 with another such
  item; a one-item list gives 0.0. Test: `tests/test_metrics.py`.
- **AC4** (B4): share with `popular = {1, 2}` on a list of 4 with one hit =
  0.25; the share only counts the first `k`; an empty list gives 0.0. Test:
  `tests/test_metrics.py`.
- **AC5** (B5): `evaluate` on a 3-user fixture returns the hand-computed
  means and the coverage over the union (each of the five values asserted on
  its own line, with distinct values); a user missing from `relevant_by_user`
  raises; an empty recommendation set raises. Test: `tests/test_metrics.py`.
- **AC6** (B6, B7): `relevant_by_user` on a small frame gives the expected
  mapping with plain ints; `top_decile_items` takes the right items for
  `n_items` = 10 (1 item) and 11 (2 items), breaks a tie by the lower index,
  and counts only `train` rows. Test: `tests/test_metrics.py`.
- **AC7** (B8): `popularity_ranking` on a fixture orders by count desc, ties
  by lower index, unrated items last in index order, and contains every item
  once. Test: `tests/test_baseline.py`.
- **AC8** (B9): `recommend_popular` skips each user's train items, returns
  exactly `k` items when enough are unseen and all unseen ones otherwise,
  treats a user absent from train as having seen nothing, and does **not**
  mask items the user rated only outside `train`. Test:
  `tests/test_baseline.py`.
- **AC9** (B10): `render_results_markdown` on a fixed `Metrics` and `EvalSet`
  gives the expected block (exact string compare). Test:
  `tests/test_metrics.py`.
- **AC10** (B11): `explore --baseline --write` on a fixture directory creates
  the file with baseline markers; a second run keeps the text outside the
  markers; `--baseline` never touches the data or split markers. Test:
  `tests/test_explore.py`.
- **AC11** (real data, `needs_data`, B8–B11): with the real files the
  baseline's `n_users` equals the validation `EvalSet.users` length from §3,
  every metric lies in `[0, 1]`, every recommended item is absent from that
  user's train items, and the top-decile `popular` set has 169 items. Test:
  `tests/test_baseline_real.py`.
- **AC12** (B12): the generated block in `notes/results.md` equals the output
  of B10 on the real data. Test: `tests/test_baseline_real.py`
  (`needs_data`); the paragraph below it is checked in review (pass 6).
- **AC13** (layering): `metrics` and `baseline` are accepted as pure core by
  `tests/test_architecture.py` over the real tree (they import pandas, NumPy,
  `math`, `dataclasses`, typing only).

## Non-functional

- **Boundaries:** `metrics.py` and `baseline.py` are pure core (already in
  the layer table); `explore.py` stays the only file that reads data and
  writes notes.
- **Data:** only aggregate metrics are written to `notes/`; fixtures are
  synthetic.
- **Model use:** none.
- **Autonomy:** the implementer adds `metrics.py`, `baseline.py`, the
  `--baseline` mode and the tests and notes above. No new dependency.

## Out of scope

- Any learned model, MF, BPR (§5, §6), re-ranking (§7).
- Test-period evaluation, per-user or per-segment breakdowns, confidence
  intervals, a random baseline row, other `k` values than 10.
- A separate `evaluate` entry-point module (see I7).

## Assumptions I made

- `Metrics` and `render_results_markdown` live in `metrics.py` (pure); the
  `evaluate` signature takes plain mappings and arrays so that steps 5 and 6
  can reuse it unchanged for MF and the re-ranker.
- Recommendation lists are Python lists or NumPy integer arrays; a mapping
  from `user_idx` to such a list is the recommendation set.
- A live check is likely owed: `explore.py` has a `main()` and gains a mode.
  Suggested steps: `uv run python -m movie_recommender.explore --baseline`
  on the real data, compare with `notes/results.md`.
- §3 must be merged before this is built (`blocked_by: 3`, already recorded).

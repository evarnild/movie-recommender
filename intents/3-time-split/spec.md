<!-- generated-by: movie-recommender/spec@0.3.0 -->
# §3 spec — Step 2: time-based train/validation/test split

Accepted intent: [intent.md](intent.md)

Written against `main` at `3a87b98`. §2 (`blocked_by`) is **not merged**
and its implementer is running: this spec relies on §2's `Dataset`
(`intents/2-load-explore-data/spec.md` B5) and `explore.py` (B12). If §2's
review changes either, this spec needs a revision before it is built.

## Sources that apply

| Source | What it settles |
| --- | --- |
| `docs/tutor-brief.md` → Step 2 | "a global time split, with the oldest 80% of ratings for train, the next 10% for validation and the newest 10% for test, cut by timestamp. For ranking evaluation, the "relevant" items for a user are the items they rated ≥ 4 in that period. Report how many validation and test users and items never appear in train, then drop them from ranking evaluation and note the number (it matters for cold start, step 7)." Checkpoint: "a test confirms that every train timestamp ≤ every validation timestamp ≤ every test timestamp." |
| `intents/2-load-explore-data/spec.md` B5, B6 | `Dataset.ratings` has columns `user_idx`, `item_idx`, `rating`, `timestamp`; indices are global and contiguous (`n_users`, `n_items`). |
| `intents/2-load-explore-data/spec.md` B12 | `explore.py` prints or writes a Markdown block between `<!-- explore:begin -->` and `<!-- explore:end -->` markers. |
| `docs/architecture.md` (layers) | `split` is a pure-core module: no `os`, `pathlib`, no import of `data`, `train`, `coldstart`. |
| `intents/3-…/intent.md` → Constraints | "Ties at a cut boundary are handled deterministically." Synthetic fixtures only; no new dependency. |

## Behaviour

**The split (pure, `split.py`)**

- **B1.** `time_split(ratings, train_frac=0.8, val_frac=0.1)` takes a
  dataframe with the columns of `Dataset.ratings` and returns a frozen
  dataclass `Split` with three dataframes, `train`, `val` and `test`, each
  with the input's columns, and the input row order preserved within each.
  Every input row is in exactly one of them.
- **B2.** The cuts are timestamp **values**, not row positions. Sort the
  timestamps; `t_train` is the timestamp at sorted position
  `ceil(train_frac × n) − 1`, and `t_val` the one at position
  `ceil((train_frac + val_frac) × n) − 1`. `train` holds the rows with
  `timestamp ≤ t_train`, `val` those with `t_train < timestamp ≤ t_val`, `test`
  those with `timestamp > t_val`. All ratings with the same timestamp go to the
  same period, so ties never straddle a cut and the result does not depend on
  row order.
- **B3.** Hence `max(train.timestamp) < min(val.timestamp)` and
  `max(val.timestamp) < min(test.timestamp)` (strict, which implies the
  brief's "≤"). Train holds at least `ceil(train_frac × n)` rows, and train
  plus validation at least `ceil((train_frac + val_frac) × n)` rows. When ties
  force a cut later, validation and test can be smaller than their requested
  share; the achieved sizes are reported (B9). *(Amended 2026-11-27 on the
  owner's yes: the first version said each period holds at least its share,
  which is false for validation and test, found by the implementer on the
  real data: 80,003 / 9,997 / 10,000.)*
- **B4.** `time_split` raises `ValueError` when: the fractions are not in
  `(0, 1)` or `train_frac + val_frac >= 1`; the input is empty; or a period
  comes out empty (for example all timestamps equal). The message says which.
- **B5.** User and item indices stay **global**: the split does not
  re-map them, and `Split` carries no new index. A user or item absent from
  `train` has no training rows but keeps its index.

**Evaluation sets (pure, `split.py`)**

- **B6.** `RELEVANT_MIN_RATING = 4` is a module constant (one home for the
  threshold, principle 4).
- **B7.** `evaluation_set(period, train)` returns a frozen dataclass
  `EvalSet` for one of the periods `val` or `test`, built from that period's
  rows and the `train` rows:
  - `relevant`: a dataframe with columns `user_idx`, `item_idx`: the rows of
    the period with `rating >= RELEVANT_MIN_RATING`, **kept only when the
    user appears in `train` and the item appears in `train`**, with
    duplicates dropped, sorted by `user_idx` then `item_idx`;
  - `users`: the sorted array of `user_idx` that have at least one row in
    `relevant` (the users ranking evaluation will score).
- **B8.** `EvalSet` also records what was dropped, as integer counts, all
  computed from the period's rows (not only the relevant ones, so the cold
  start numbers describe the data):
  - `n_users_in_period`, `n_items_in_period`: distinct users and items with
    at least one rating in the period;
  - `n_users_cold`, `n_items_cold`: those among them absent from `train`;
  - `n_ratings`, `n_ratings_cold`: ratings in the period, and those whose
    user or item is absent from `train`;
  - `n_relevant_raw`: ratings `>= 4` in the period, before dropping;
  - `n_relevant_dropped`: of those, the ones dropped because the user or the
    item is absent from `train`;
  - `n_users_without_relevant`: users in the period, present in `train`,
    that have no relevant rating left (they are not in `users`).
- **B9.** `render_split_markdown(split, val_eval, test_eval)` (pure) returns a
  Markdown block with: a table of rows and share per period, the timestamp
  range of each period as UTC dates, and one table per evaluation period with
  the B8 counts.

**Reporting (I/O, `explore.py`)**

- **B10.** `python -m movie_recommender.explore --split` loads the dataset
  (§2), splits it and prints the B9 block; with `--write <path>` it writes the
  block into that file between the markers `<!-- split:begin -->` and
  `<!-- split:end -->`, in the way §2's B12 does for its own markers
  (text outside untouched, file and markers created when missing). Without
  `--split` the command behaves as §2 specified.
- **B11.** `notes/split.md` is committed: the generated block, plus a short
  hand-written paragraph that says what the cold counts mean for step 7 and
  quotes only numbers present in the block.

## Interpretations

- **I1.** "Oldest 80% / next 10% / newest 10% of ratings, cut by timestamp":
  read as cuts at the 80th and 90th percentile **timestamp values**, so that
  no timestamp is shared by two periods (B2). The brief's checkpoint is
  non-strict (`≤`); the stricter `<` is the reading that makes the result
  independent of the order of rows with equal timestamps, which is the
  intent's "ties handled deterministically". Consequence: the periods can be
  slightly larger than 80/10/10; the real sizes are reported. Code comment at
  `time_split`.
- **I2.** "Relevant items ... rated ≥ 4 in that period": relevance is judged
  per period only; a rating of 5 in the test period for an item the user
  rated in train is still relevant (re-recommending is excluded later by
  masking train-seen items, step 3 and step 5, not here).
- **I3.** "Drop them from ranking evaluation": read as dropping from
  `relevant` (and so from `users`) every row whose user or whose item is
  absent from train, because a model cannot score what it has not seen. The
  counts (B8) are what step 7 uses. Code comment at `evaluation_set`.
- **I4.** "How many validation and test users and items never appear in
  train": counted over all ratings in the period, not only the relevant ones
  (B8).
- **I5.** Indices stay global (B5): the models of step 4 size their
  embeddings with `Dataset.n_users` and `n_items`, so cold ids need no
  special index.
- **I6.** `Split` holds `train`, `val` and `test` only. Which items a user
  has already seen in train (for masking) is derived from `train` by the
  steps that need it.

## Acceptance criteria

- **AC1** (B1, B3): on a fixture of 20 ratings with distinct timestamps,
  `train`, `val`, `test` have 16, 2 and 2 rows, are disjoint, cover all rows,
  keep the input order within each period, and `max(train.ts) < min(val.ts)`,
  `max(val.ts) < min(test.ts)`. Test: `tests/test_split.py` (the checkpoint
  test).
- **AC2** (B2): on a fixture where the timestamp at a cut is shared by
  several rows, all rows with that timestamp land in the same period, and
  shuffling the input rows gives the same period contents. Test:
  `tests/test_split.py` (two cases: ties, shuffle).
- **AC3** (B2): the cut positions are `ceil(frac × n) − 1`: a 10-row
  fixture with `train_frac=0.8, val_frac=0.1` gives 8, 1 and 1 rows (not 7/2/1
  or 9/0/1). Test: `tests/test_split.py`.
- **AC4** (B4): each of the four error cases raises `ValueError` with its
  message. Tests: `tests/test_split.py`, one per case.
- **AC5** (B5): indices in the three periods are the input's, unchanged.
  Test: `tests/test_split.py`.
- **AC6** (B6, B7): on a hand-built fixture (train and period with a cold
  user, a cold item, a rating of 3 and rating of 4 and 5 for an in-train
  pair), `relevant` holds exactly the expected pairs, sorted and
  deduplicated, and `users` the expected array. A rating of 3 is excluded; a
  rating of 4 is included (boundary). Test: `tests/test_split.py`.
- **AC7** (B8): the same fixture's nine counts equal the hand-computed values,
  each asserted separately (so that a wrong count fails a specific line).
  Test: `tests/test_split.py`.
- **AC8** (B9): `render_split_markdown` on a small fixture contains the
  expected lines (exact string compare of the tables). Test:
  `tests/test_split.py`.
- **AC9** (B10): `explore --split --write` on a fixture directory creates the
  file with `split` markers, and running it again keeps text outside the
  markers and replaces the block; `explore` without `--split` writes no split
  block. Test: `tests/test_explore.py`.
- **AC10** (real data; `needs_data`, B1–B3): with the real files the three
  periods sum to 100,000 ratings, are strictly time-ordered, train holds at
  least 80,000 rows and train plus validation at least 90,000. Test:
  `tests/test_split_real.py`. *(Amended 2026-11-27 with B3.)*
- **AC11** (B11): the generated block in `notes/split.md` equals the output of
  B9 on the real data. Test: `tests/test_split_real.py` (`needs_data`); the
  paragraph below it is checked in review (pass 6).
- **AC12** (layering): the layer checker accepts `split` as a pure-core
  module with the `time_split`, `evaluation_set` and `render_split_markdown`
  code. Test: §1's `tests/test_architecture.py` over the real tree.

## Non-functional

- **Boundaries:** `split.py` is pure core (it imports pandas and NumPy, not
  `data`, not file-system modules). The command line stays in `explore.py`
  (I/O layer); `split` does not parse arguments.
- **Data:** only aggregate counts and dates are written to `notes/`; no
  user-level data. Fixtures are synthetic.
- **Model use:** none.
- **Autonomy:** the implementer changes `split.py` (new), `explore.py`
  (the `--split` flag) and the tests and notes listed above. No new
  dependency.

## Out of scope

- Masking train-seen items, ranking, metrics (§4, §6).
- Per-user or leave-one-out splits, k-fold, a random split.
- Re-mapping indices to the training set.
- Items' release dates or any use of `u.item` beyond what §2 loads.

## Assumptions I made

- `Split` and `EvalSet` are frozen dataclasses in `split.py`; `train` /
  `val` / `test` are pandas dataframes with the §2 column names.
- Dates in the report are UTC (`pd.to_datetime(..., unit="s", utc=True)`).
- The achieved split sizes may exceed 80/10/10 because of ties; with 100,000
  ratings and second-resolution timestamps the difference is expected to be
  small, but it is measured, not assumed (AC10 and `notes/split.md`).
- `explore.py` grows the `--split` flag (its `main()` is a live-check path
  per `REVIEW-POLICY.md`, so a live check is likely owed: run
  `python -m movie_recommender.explore --split` on the real data and compare
  with `notes/split.md`). The owner confirms at the spec stop.
- This spec depends on §2 being merged as specified; `blocked_by: 2` is
  already recorded.

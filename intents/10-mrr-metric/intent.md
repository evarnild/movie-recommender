<!-- generated-by: movie-recommender/intent@0.3.0 -->
# §10 — Add MRR (mean reciprocal rank) to the evaluation harness

**Type:** feature
**Originator:** me (Eric), after reading ZDF's algorithm-transparency pages (https://algorithmen.zdf.de)
**Source:** https://algorithmen.zdf.de/metriken (via the fetch agent's reading in this conversation, 2026-11-30): "Primary ranking metric is MRR, with NDCG as a supplement" — to be re-read at spec time; `docs/tutor-brief.md` → Step 3 (the metric list, which has no MRR)

## Problem

ZDF's public description of how it evaluates its recommenders names MRR
as the primary ranking metric and NDCG as a supplement. This project's
harness reports Recall@k and NDCG@k but not MRR, so a comparison with ZDF's
published evaluation (and an interview answer to "why Recall and not MRR?")
has no number behind it. The three results tables (`baseline`, `rank`, and the
`mmr` sweep once §7 ships) cannot show it either.

## Outcome

- `metrics.py` has `mrr_at_k(recommended, relevant, k)`: the reciprocal of the
  1-based rank of the first relevant item in the first `k`, or 0 if none, with a
  test on a toy example computed by hand.
- `Metrics` and `evaluate` carry the mean over users as `mrr`, and every
  generated block (`baseline`, `rank`, `mmr`) shows an `MRR@10` column; the
  committed blocks in `notes/results.md` are regenerated from the code, and
  every previously reported number is unchanged.
- The notes say, from the regenerated numbers only, how MRR orders popularity,
  MF (MSE) and MF (BPR), and whether that agrees with Recall and NDCG.

## Constraints

Python/uv project, `src/movie_recommender/`, `tests/`. No real MovieLens data
or secrets committed (`data/` is gitignored), so tests use tiny synthetic
fixtures. No new dependency. Tests are pytest and run under `npm run verify`.
Existing tests keep their assertions on the existing columns (a test that
compares an exact block string is updated for the new column, never loosened).
The test period stays unread; nothing is tuned. Each regenerated block must
reproduce byte for byte on a second run, and the numbers in the notes' prose
come from the blocks.

## Type-specific questions

### Feature
- **Users:** Eric, for the interview answer on ranking metrics and for any
  comparison with ZDF's published evaluation.
- **What exists today:** `recall_at_k`, `ndcg_at_k`, coverage, diversity and
  popularity share in `metrics.py`; `Metrics` has five metric fields and
  `n_users`; `render_results_markdown` and `render_ranking_markdown` print them
  (and §7 adds `render_mmr_markdown`); the committed blocks in `notes/results.md`.
- **Open design questions:** where MRR sits in the table (after NDCG); whether the
  cut-off is `k` (assumed: MRR@10, a first hit beyond rank 10 scores 0) or
  unbounded; whether to read ZDF's exact definition before specifying (assumed: yes,
  the spec quotes the page); whether the `mmr` block's recall-change column also
  gets an MRR counterpart (assumed: no); whether `PROGRESS.md` or the §9 notes
  should quote it (assumed: §9 builds on top of this intent).

## Assumptions I made

- Built by the agents through the SDLC kit; the tutor brief's rule 1 ("Eric types
  all code") is overridden, as for §1–§9.
- A feature, not an adjustment: it changes `Metrics`, three render functions, the
  tests that pin their exact strings and the committed blocks, which is more than
  5 files and 60 lines and touches core code. "When in doubt, it is a feature."
- **`blocked_by` §7**: §7 is being built now and adds `render_mmr_markdown`,
  `evaluate` call sites and an `mmr` block; building MRR in parallel would
  conflict in `metrics.py`, `explore.py` and `notes/results.md`. Recorded in
  `metadata.yml`.
- **Order against §9 (wrap-up)**: §9 is `blocked_by` §7 only. If this intent
  merges after §9, the §9 notes will not mention MRR and need a follow-up edit;
  if you want MRR in the notes from the start, §9 should also be `blocked_by` §10.
  I have not changed §9's metadata; that is your call.
- The ZDF material was read by a fetch agent, not by me, and the site has
  inconsistencies it flagged (diversity defined two ways, a placeholder phrase);
  the spec must re-read `https://algorithmen.zdf.de/metriken` before quoting any
  formula.

<!-- generated-by: movie-recommender/intent@0.3.0 -->
# §6 — Step 5: from rating prediction to ranking (MSE vs BPR)

**Type:** feature
**Originator:** me (Eric), from docs/tutor-brief.md
**Source:** docs/tutor-brief.md → "Step 5 — From rating prediction to ranking"

## Problem

A model trained on rating error is not necessarily good at ranking: on MovieLens it often loses to popularity on Recall@10. We need to measure that honestly and, if it loses, try a ranking loss.

## Outcome

- Score all items per user, mask train-seen items, take the top 10 and run the §4 harness; popularity vs MF-MSE in `notes/results.md` on all five metrics.
- 5b (done if 5a loses): implicit feedback (rated ≥ 4 is positive), sampled unrated negatives, BPR loss `-log(sigmoid(pos - neg))`, re-evaluated in the same table.
- The notes say plainly whether MF beat popularity, and why or why not.

## Constraints

Python/uv project, `src/movie_recommender/`, `tests/`. No real MovieLens data or secrets committed (`data/` is gitignored; the licence forbids redistribution), so tests use tiny synthetic fixtures. No new dependency without a line in plan.md saying why. Tests are pytest and run under `npm run verify`. Report honestly; no tuning on the test set.

## Type-specific questions

### Feature
- **Users:** Eric, for the "MSE didn't rank well" interview point.
- **What exists today:** Trained MF (§5) and metrics (§4).
- **Open design questions:** Whether 5b stays in this intent or is split off if 5a already wins (assumed in: the brief calls it recommended if 5a loses); the negative sampling strategy and seed.

## Assumptions I made

- Built by the agents through the SDLC kit. This overrides `docs/tutor-brief.md` rule 1 ("Eric types all code"): Eric said to forget that.
- Read `src/recsys/` in the brief as `src/movie_recommender/` (PROGRESS.md decision).

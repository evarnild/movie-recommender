<!-- generated-by: movie-recommender/intent@0.3.0 -->
# §4 — Step 3: evaluation metrics and popularity baseline

**Type:** feature
**Originator:** me (Eric), from docs/tutor-brief.md
**Source:** docs/tutor-brief.md → "Step 3 — Evaluation harness and popularity baseline"

## Problem

There is no way to say whether any recommender is good. Metrics must exist before models, with a baseline to beat, and diversity must be measured next to accuracy because a public broadcaster must weigh both.

## Outcome

- `metrics.py`: `recall_at_k`, `ndcg_at_k`, catalogue `coverage`, `intra_list_diversity` (mean pairwise Jaccard distance on genre vectors) and `popularity_bias`, each with a pytest test on a toy example computed by hand.
- `baseline.py` recommends the most popular train items the user has not seen.
- `notes/results.md` holds the popularity baseline's table on validation at k = 10.

## Constraints

Python/uv project, `src/movie_recommender/`, `tests/`. No real MovieLens data or secrets committed (`data/` is gitignored; the licence forbids redistribution), so tests use tiny synthetic fixtures. No new dependency without a line in plan.md saying why. Tests are pytest and run under `npm run verify`. Never tune on the test set; the baseline is reported on validation.

## Type-specific questions

### Feature
- **Users:** Eric, and the later model comparisons.
- **What exists today:** The split from §3.
- **Open design questions:** Popularity bias as mean train popularity or as share from the top 10%; how the evaluation function takes a recommender (a callable returning ranked item ids).

## Assumptions I made

- Built by the agents through the SDLC kit. This overrides `docs/tutor-brief.md` rule 1 ("Eric types all code"): Eric said to forget that.
- Read `src/recsys/` in the brief as `src/movie_recommender/` (PROGRESS.md decision).

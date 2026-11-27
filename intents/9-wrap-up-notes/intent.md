<!-- generated-by: movie-recommender/intent@0.3.0 -->
# §9 — Step 8: wrap-up, README and interview notes

**Type:** feature
**Originator:** me (Eric), from docs/tutor-brief.md
**Source:** docs/tutor-brief.md → "Step 8 — Wrap-up"

## Problem

The project only helps the interview if its results can be told: what was built, the table, the chart and the lessons, with Eric's own numbers and wording.

## Outcome

- `uv run pytest` and `npm run verify` pass on `main`.
- `notes/README.md`: what was built, the results table, the chart, surprises, next steps at a real broadcaster.
- `notes/interview.md`: three talking points (cost of diversity in recall points; why MSE didn't rank well; cold start) using measured numbers only. Eric supplies or edits the wording.

## Constraints

Numbers come from `notes/results.md`; none invented. Docs only, no product code. The talking points need Eric's own words, so the owner reviews them before accepting. Python/uv project, `src/movie_recommender/`, `tests/`. No real MovieLens data or secrets committed (`data/` is gitignored; the licence forbids redistribution), so tests use tiny synthetic fixtures. No new dependency without a line in plan.md saying why. Tests are pytest and run under `npm run verify`.

## Type-specific questions

### Feature
- **Users:** Eric, in the job interview for ZDF Sparks.
- **What exists today:** Notes scattered per step.
- **Open design questions:** Whether the talking points are drafted for Eric to rewrite.

## Assumptions I made

- Built by the agents through the SDLC kit. This overrides `docs/tutor-brief.md` rule 1 ("Eric types all code"): Eric said to forget that.
- Read `src/recsys/` in the brief as `src/movie_recommender/` (PROGRESS.md decision).
- Expect the size to exceed the adjustment cap, hence a feature.
- If §8 (optional) is skipped, the cold-start talking point is dropped.

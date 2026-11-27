<!-- generated-by: movie-recommender/intent@0.3.0 -->
# §3 — Step 2: time-based train/validation/test split

**Type:** feature
**Originator:** me (Eric), from docs/tutor-brief.md
**Source:** docs/tutor-brief.md → "Step 2 — Time-based split"

## Problem

A random split leaks the future into training and makes evaluation optimistic. There is no split, and ranking evaluation needs a definition of "relevant" items and a rule for users and items unseen in train.

## Outcome

- `split.py` cuts by timestamp: oldest 80% train, next 10% validation, newest 10% test.
- Relevant items per user in a period are the items rated ≥ 4 in it. Validation and test users and items absent from train are counted, reported and dropped from ranking evaluation.
- A test confirms max(train ts) ≤ min(val ts) and max(val ts) ≤ min(test ts); the dropped counts are recorded in `notes/`.

## Constraints

Python/uv project, `src/movie_recommender/`, `tests/`. No real MovieLens data or secrets committed (`data/` is gitignored; the licence forbids redistribution), so tests use tiny synthetic fixtures. No new dependency without a line in plan.md saying why. Tests are pytest and run under `npm run verify`. Ties at a cut boundary are handled deterministically.

## Type-specific questions

### Feature
- **Users:** Eric, and every later evaluation.
- **What exists today:** Loaded, reindexed data from §2.
- **Open design questions:** Cut by timestamp quantile (the brief) or by rating count; how ties are broken; whether indices stay global or are re-mapped to train.

## Assumptions I made

- Built by the agents through the SDLC kit. This overrides `docs/tutor-brief.md` rule 1 ("Eric types all code"): Eric said to forget that.
- Read `src/recsys/` in the brief as `src/movie_recommender/` (PROGRESS.md decision).

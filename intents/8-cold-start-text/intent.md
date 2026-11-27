<!-- generated-by: movie-recommender/intent@0.3.0 -->
# §8 — Step 7 (optional): cold start from text embeddings

**Type:** feature
**Originator:** me (Eric), from docs/tutor-brief.md
**Source:** docs/tutor-brief.md → "Step 7 — Cold start from text"

## Problem

New titles arrive with no viewing data. MovieLens 100K has only title, year and genres, so this can only demonstrate the mechanism, but it is the cold-start story for a media library.

## Outcome

- 50 items are hidden from training to simulate new titles; "title (year), genres" is embedded with `sentence-transformers` (a multilingual model).
- `coldstart.py` recommends new items by cosine similarity to items the user rated ≥ 4, compared with random choice among the new items, in `notes/results.md`.
- Tests use a fake embedder; no model download in the suite.

## Constraints

Python/uv project, `src/movie_recommender/`, `tests/`. No real MovieLens data or secrets committed (`data/` is gitignored; the licence forbids redistribution), so tests use tiny synthetic fixtures. No new dependency without a line in plan.md saying why. Tests are pytest and run under `npm run verify`. Adds `sentence-transformers` (heavy): the plan must justify it and its weight. The model download is the only network call and stays outside tests. Optional: may be deferred.

## Type-specific questions

### Feature
- **Users:** Eric, for the cold-start interview point.
- **What exists today:** Nothing.
- **Open design questions:** Which 50 items (seeded random vs popular); whether `sentence-transformers` is an optional extra.

## Assumptions I made

- Built by the agents through the SDLC kit. This overrides `docs/tutor-brief.md` rule 1 ("Eric types all code"): Eric said to forget that.
- Read `src/recsys/` in the brief as `src/movie_recommender/` (PROGRESS.md decision).
- Optional per the brief; the owner may set `status: deferred`.

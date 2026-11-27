<!-- generated-by: movie-recommender/intent@0.3.0 -->
# §2 — Step 1: load and explore MovieLens 100K

**Type:** feature
**Originator:** me (Eric), from docs/tutor-brief.md
**Source:** docs/tutor-brief.md → "Step 1 — Load and explore the data"

## Problem

There is no tested way to load ratings and items, map ids to contiguous indices or see the data's shape (sparsity, long tail). Nothing downstream has inputs without it.

## Outcome

- `data.py` loads `u.data` (tab) and `u.item` (pipe, latin-1), maps user and item ids to contiguous 0-based indices and returns dataframes plus an items × 19 genre matrix.
- With the real data present: 943 users, 1,682 items, 100,000 ratings (an integration check, skipped when `data/` is absent). A test on a synthetic fixture checks the indices are contiguous.
- `notes/data.md` states users, items, ratings, sparsity, the rating distribution and the share of ratings going to the top 10% most popular items, all computed, none invented.

## Constraints

Python/uv project, `src/movie_recommender/`, `tests/`. No real MovieLens data or secrets committed (`data/` is gitignored; the licence forbids redistribution), so tests use tiny synthetic fixtures. No new dependency without a line in plan.md saying why. Tests are pytest and run under `npm run verify`. The data path comes from §1's configuration.

## Type-specific questions

### Feature
- **Users:** Eric, as he prepares to explain the dataset in an interview.
- **What exists today:** Partial `load_ratings` and `load_items` with hardcoded paths.
- **Open design questions:** Return type (a small dataclass vs a tuple); keep the original ids for display; where the exploration numbers are produced (a `python -m` entry under `src/`).

## Assumptions I made

- Built by the agents through the SDLC kit. This overrides `docs/tutor-brief.md` rule 1 ("Eric types all code"): Eric said to forget that.
- Read `src/recsys/` in the brief as `src/movie_recommender/` (PROGRESS.md decision).

<!-- generated-by: movie-recommender/intent@0.3.0 -->
# §1 — Finish the project scaffolding: verify, lint, architecture, layout

**Type:** feature
**Originator:** me (Eric), from docs/tutor-brief.md
**Source:** docs/tutor-brief.md → "Step 0 — Setup"

## Problem

The kit's `npm run verify` only runs the kit's own Node tests, so a Python change can pass `verify` with failing tests or lint errors. `CLAUDE.md` → Architecture says "None yet", `CORE_CODE` is the generic `^src/`, the size budget is unset, and `CLAUDE.md` still points agents at the old tutor rules. `src/movie_recommender/data.py` hardcodes an absolute `c:/users/eric/...` data path and `tests/` is empty. Step 0 of the brief (uv, torch, data on disk) is done.

## Outcome

- `npm run verify` runs the kit tests **and** `uv run pytest` **and** lint (one command), and fails when any fails.
- `CLAUDE.md` → Architecture is written: module map (data, split, metrics, baseline, model, train, rerank, coldstart), the boundary between pure tested logic and I/O (dataset files, model files, sentence-embedding download), and where the data path is configured (no absolute paths).
- `CORE_CODE`, the size budget (`npm run size:baseline -- --write`), `docs/architecture.md`, the live-check paths and the Reviewed-tier "by meaning" paths are set for the Python layout; `npm run setup:worktree` runs `uv sync`.
- The tutor-brief rules are marked superseded (agents write the code); the role of `PROGRESS.md` is stated; the `notes/` and `tests/` layout exists and `.gitignore` covers `data/`.

## Constraints

Python/uv project, `src/movie_recommender/`, `tests/`. No real MovieLens data or secrets committed (`data/` is gitignored; the licence forbids redistribution), so tests use tiny synthetic fixtures. No new dependency without a line in plan.md saying why. Tests are pytest and run under `npm run verify`. Out of scope: any recommender logic (steps are §2–§9). The hardcoded data path is fixed here only as a configurable data-dir setting; loading logic stays in §2.

## Type-specific questions

### Feature
- **Users:** Eric (owner) and the implementer/reviewer agents.
- **What exists today:** uv project with torch, numpy, pandas, matplotlib, pytest; `data.py` with two partial loaders; the kit scripts; the kit files not yet committed.
- **Open design questions:** Which linter and type checker (ruff, plus mypy or pyright?); how the data directory is configured (env var `MOVIELENS_DIR` vs a default `data/ml-100k` relative to the repo root); whether a marker is needed for slow torch tests; what, if anything, owes a live check (probably training on the real data).

## Assumptions I made

- Built by the agents through the SDLC kit. This overrides `docs/tutor-brief.md` rule 1 ("Eric types all code"): Eric said to forget that.
- Read `src/recsys/` in the brief as `src/movie_recommender/` (PROGRESS.md decision).
- ruff is the linter (a new dev dependency, to be justified in the plan).

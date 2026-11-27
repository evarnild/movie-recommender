<!-- generated-by: movie-recommender/intent@0.3.0 -->
# §5 — Step 4: matrix factorisation in PyTorch

**Type:** feature
**Originator:** me (Eric), from docs/tutor-brief.md
**Source:** docs/tutor-brief.md → "Step 4 — Matrix factorisation in PyTorch"

## Problem

There is no learned model. The project needs an embedding-based rating predictor, trained reproducibly, to compare with the popularity baseline.

## Outcome

- `model.py`: `MatrixFactorization(n_users, n_items, dim=32)` with user and item embeddings, biases and a global mean; `forward(users, items)` returns predicted ratings.
- `train.py`: `Dataset`/`DataLoader` with shuffling, MSELoss, AdamW with weight decay, validation RMSE per epoch, early stopping (patience 3), best `state_dict` saved, seeded.
- Tests: output shape; a saved and reloaded model gives identical predictions. A run on real data shows training loss falling and validation RMSE clearly below the global-mean baseline (numbers in `notes/results.md`).

## Constraints

Python/uv project, `src/movie_recommender/`, `tests/`. No real MovieLens data or secrets committed (`data/` is gitignored; the licence forbids redistribution), so tests use tiny synthetic fixtures. No new dependency without a line in plan.md saying why. Tests are pytest and run under `npm run verify`. CPU-only torch. The suite trains on a tiny synthetic fixture for a couple of steps, never on real data. Model files are written under a gitignored directory.

## Type-specific questions

### Feature
- **Users:** Eric, explaining embeddings in the interview.
- **What exists today:** The split and data loading.
- **Open design questions:** Where seeds are set; checkpoint location; the global mean comes from train only.

## Assumptions I made

- Built by the agents through the SDLC kit. This overrides `docs/tutor-brief.md` rule 1 ("Eric types all code"): Eric said to forget that.
- Read `src/recsys/` in the brief as `src/movie_recommender/` (PROGRESS.md decision).
- A live check is likely owed for the real-data training run (to be settled in §1).

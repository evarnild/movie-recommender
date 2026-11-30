# movie-recommender

A small PyTorch recommender on MovieLens 100K (learning project). See `docs/tutor-brief.md`.

Run with the AI-native SDLC from the start.

A Python package (`src/movie_recommender/`, managed with `uv`) sits next to the
process kit (Node scripts, `intents/`). See [`sdlc.md`](sdlc.md) for how a change
moves from intent to merge, [`OVERVIEW.md`](OVERVIEW.md) for the snapshot,
and `npm run queue` for what is queued.

```
npm run verify        # kit tests, ruff, pytest: the one check before a change is done
npm run lint:py       # ruff on src/ and tests/
npm run test:py       # pytest (needs_data tests skip without MovieLens)
npm run setup:worktree # uv sync
npm run check:intent  # does this branch match its intent?
npm run queue         # every intent by status, generated from metadata.yml
uv run python -m movie_recommender.explore --write notes/data.md   # data summary into notes/data.md
uv run python -m movie_recommender.explore --split --write notes/split.md   # time split and cold-start counts into notes/split.md
uv run python -m movie_recommender.explore --baseline --write notes/results.md   # popularity baseline on validation into notes/results.md
uv run python -m movie_recommender.explore --train --write notes/results.md   # train the matrix factorisation (checkpoints/mf.pt) and add its validation RMSE to notes/results.md
uv run python -m movie_recommender.explore --rank --write notes/results.md   # train MF with MSE (checkpoints/mf.pt) and BPR (checkpoints/mf_bpr.pt), compare both with popularity on the five ranking metrics in notes/results.md
uv run python -m movie_recommender.explore --mmr --write notes/results.md   # re-rank the BPR model's top 50 with MMR for lambda 1.0 to 0.5 (genre Jaccard and embedding cosine), add the sweep to notes/results.md and draw the figure (`--figure PATH` to choose where, default notes/accuracy_vs_diversity.png)
```

The kit needs Node ≥ 22; the Python side needs `uv`.

# Progress

Maintained by the coordinator at each merge: one line each for "last session" and "next".
current step: 0 (Setup), almost done; then 1a
last session: 2026-11-25 — uv fixed (standalone install, pyenv shim removed), MovieLens 100K in data/ml-100k/ (100,000 / 1,682 / 943 verified), torch 2.15.0+cpu checkpoint passes.
results so far: none yet
open questions / things Eric found hard: pyenv vs uv PATH confusion (resolved); TLS cert error on the download (downloaded via browser).
decision: package name stays `movie_recommender` (Option A). Read every `src/recsys/` in docs/tutor-brief.md as `src/movie_recommender/`.
next: Delete the stray empty `recsys/` folder at the root. Then Step 1a — `data.py`: load u.data and u.item, contiguous indices, genre matrix. Checkpoint: 943 / 1,682 / 100,000 and one pytest test.

<!-- generated-by: movie-recommender/review@0.3.0 -->
# §1 review — Finish the project scaffolding: verify, lint, architecture, layout

verdict: rework
tier: reviewed
reviewed-commit: 11e9c891328de1d1e4f56e3cf5c60ff74e3dc61b
round: 1
sampled: no
run: auto
live-check: owed

Tier set by input 1, the paths: the diff edits `REVIEW-POLICY.md` and
`scripts/intent-check-lib.mjs`, which are Reviewed by path. Input 3 (two HIGH
findings) would also escalate it. `review_tier:` in metadata is empty.
`npm run sdlc:scan -- --sample-due auto --exclude 1`: `sampled: no`.

## Passes
| # | Pass | Result |
| --- | --- | --- |
| 1 | Intent and plan match | pass |
| 2 | Type check | pass (PASS) |
| 3 | Behaviour against the spec | findings (1): B6 met in code but not proven (see pass 4); AC1–AC10 otherwise met |
| 4 | Tests prove the behaviour | findings (2): 4 behavioural survivors (`conftest.py:13`, `data.py:9,19,24`); 3 near-equivalent survivors in the checker |
| 5 | Conventions (`CLAUDE.md`) | pass |
| 6 | Numbers in prose | pass |
| 7 | Documentation | findings (2), LOW |
| 8 | Guardrails and hygiene | pass |
| 9 | Repository-specific footguns | pass (list is empty); one candidate proposed below |
| 10 | Architecture | findings (1), LOW |

## Type check
```
> movie-recommender@0.0.0 check:intent
> node scripts/check-intent.mjs

type-check: PASS (intent 1, feature)
  note:  25 file(s), 655 line(s) changed outside intents/.
exit: 0
```

## Findings
- **HIGH** `tests/conftest.py:13` and `tests/test_conftest_skip.py:3-8,28,35`: the skip logic is not proven to skip only `needs_data` tests.
  - Mutant F3 changes `if "needs_data" in item.keywords:` to `if True:`. It survives without data (`31 skipped`, exit 0, so `npm run verify` stays green with the whole Python suite skipped) and with `MOVIELENS_DIR` set to real data (`31 passed`).
  - Cause: the pytester fixture `TEST_BODY` holds only one marked test, so "skip everything" and "skip the marked one" look the same. This breaks the premise of B4/B1: the unmarked suite always runs.
  - Needs rework: add an unmarked test to `TEST_BODY` and assert `result.assert_outcomes(passed=1, skipped=1)` in `test_skipped_when_data_absent` and `assert_outcomes(passed=2)` in `test_runs_when_data_present`.
- **HIGH** `src/movie_recommender/data.py:9,19,24`: B6 ("its two loaders take their paths from `data_dir()`") is in the code but no test fails when it is undone.
  - AC4 (`test_no_absolute_paths`) only rules out drive-letter paths. `load_ratings`/`load_items` are never called by the suite.
  - Surviving mutants, with and without data: D1b `data_dir() / "u.data"` → `"data/ml-100k/u.data"` (line 9); D2 `"u.genre"` → `"u.genres"` (line 19); D3 `"u.item"` → `"u.items"` (line 24).
  - Needs rework: add a test that sets `MOVIELENS_DIR` to `tmp_path` holding tiny synthetic `u.data`, `u.genre` and `u.item` files (no real data) and asserts that `load_ratings()` and `load_items()` return those rows. It covers path wiring only; the loading logic stays §2's.
- **LOW** `tests/architecture_check.py:25`: the comment says "Top-level packages that the config and pure layers never import". The code applies `FORBIDDEN_EXTERNAL` to the pure layer only (`config` imports `os`/`pathlib` by design). Needs rework: change it to "that the pure layer never imports".
- **LOW** `tests/test_architecture.py:67`: `test_real_tree_is_compliant` uses `PACKAGE_DIR.glob("*.py")`. A module in a subpackage escapes both the layer rules and the "not in the layer table" rule, while `docs/architecture.md:40-41` says "A module that exists but is missing from this list fails the test". Worth a look (no subpackage exists today; `test_no_absolute_paths` already uses `rglob`).
- **LOW** three checker mutants survive and are judged equivalent or near-equivalent. Worth a look, no rework: A15 `tests/architecture_check.py:51` (`len(parts) > 1` → `>= 1`); A17 `:58-59` (removing `elif node.level == 0: return []`); A22 `:81` (dropping `target_layer is not None and`).
- **LOW** stale comments, Worth a look (out of the spec's file list): `scripts/spawn-intent.mjs:8` still says "§1 picks the stack, so the kit defines none" for `setup:worktree`; `scripts/size-budget-lib.mjs:24-26` points at `docs/architecture.md` principle 8 for which files are budgeted, but principle 8 does not name them (only `CLAUDE.md` → Architecture does).

Mutants the rework is expected to kill (re-run by the coordinator):
- F3: `tests/conftest.py:13` `if "needs_data" in item.keywords:` → `if True:`
- D1b: `src/movie_recommender/data.py:9` `data_dir() / "u.data"` → `"data/ml-100k/u.data"`
- D2: `src/movie_recommender/data.py:19` `data_dir() / "u.genre"` → `data_dir() / "u.genres"`
- D3: `src/movie_recommender/data.py:24` `data_dir() / "u.item"` → `data_dir() / "u.items"`

Other survivors, equivalent or out of scope: A15, A17, A22 (above); P2 `pyproject.toml` ruff `select` without `"I"` and P3 `line-length` 100 → 200 (configuration, not behaviour).

Killed (44): `config.py` C1–C5; `conftest.py` F1, F2, F4; `architecture_check.py` A1–A14, A16, A18–A21, A23–A29; `pyproject.toml` P1 (`addopts`); JS J1–J6 (`CORE_CODE` and `BUDGETED` variants).

Proposed pass-9 footgun (for the owner to add if it recurs): "A test-selection hook (skip or deselect logic) can silence the whole suite and leave `verify` green. Its test must include an item that has to keep running."

## Not checked
- **AC8 in a fresh worktree:** `npm run setup:worktree` ran (exit 0) only in the existing, already-synced worktree. B2's "no network once synced" was not tested offline.
- **Ruff configuration:** `select` and `line-length` in `pyproject.toml` have no test (P2 and P3 survive); checked by reading and by `ruff check` passing.
- **`package.json` scripts:** the `verify` chain, `lint:py` and `test:py` are proven only by the AC1 manual plants, not by an automated test (per spec).
- **Mutant runs:** Python mutants ran `uv run ruff check src tests` plus the full `uv run pytest`, not the Node kit tests. JS mutants ran the full `node --test "scripts/*.test.mjs"`; their kill was read from the exit code, not from the failing test's name.
- **Platform:** Windows only. POSIX behaviour of `&&` in npm scripts and of `Path(__file__).parents[2]` was not run.
- **`data.py` loaders end to end:** `python -m movie_recommender.data` ran once; `load_items` (`u.genre`, `u.item`) was not run.
- **`docs/sdlc-grid.md`** still describes the pre-§1 state; it is generated by `/grid`, so it is not judged here.
- **Branch position:** the branch is behind `main` (bookkeeping commits for §2 and §3). Rebase conflicts were not checked.

## Live check
- owed: `REVIEW-POLICY.md` → "Live checks" rule 1, as this branch writes it: "any `__main__.py` or module with a `main()` entry point". The diff touches `src/movie_recommender/data.py`, which has `def main()` and `if __name__ == "__main__":`. The plan's Validation says "Live check: none", but that predates the rule this change adds.
- steps (PowerShell):
  1. `cd C:\Users\eric\src\movie-recommender-wt\1-scaffold-python-project`, then `$env:MOVIELENS_DIR = "C:\Users\eric\src\movie-recommender\data\ml-100k"`, then `uv run python -m movie_recommender.data`
  2. In that shell, `npm run verify`
  3. `Remove-Item Env:MOVIELENS_DIR`, then `uv run python -m movie_recommender.data` again
- you should see:
  1. The first five rating rows, `196 242 3 881250949` through `166 346 1 886397596`, under `user_id item_id rating timestamp`.
  2. The kit tests, then `All checks passed!`, then `31 passed` with nothing skipped.
  3. A `FileNotFoundError` naming `...\1-scaffold-python-project\data\ml-100k\u.data` (the default resolves to the repo's `data/ml-100k`, with no `c:/users/...` path).

## Verified myself vs. taken on trust
Verified by the reviewer, in the worktree on 11e9c89:
- `npm run verify`: exit 0 (kit `373 pass`, ruff `All checks passed!`, pytest `30 passed, 1 skipped`).
- `npm run check:intent`: PASS. `npm run size:baseline`: `{}`, no drift.
- AC1: a planted failing test made `verify` exit 1 after the kit tests; a planted `import os` made it exit 1 at `lint:py` with pytest never started. Both files removed.
- AC2: with real data `31 passed`; with an empty `MOVIELENS_DIR` `30 passed, 1 skipped`, reason `MovieLens 100K not found`.
- AC4: `grep -rn "c:/" src/` matched only gitignored `__pycache__` binaries.
- AC8: `npm run setup:worktree` exit 0; ruff 0.17.6; dev tree is pytest and ruff only.
- AC9, AC10: documents read against B14–B16; `git check-ignore` lists all three paths; `notes/.gitkeep` tracked.
- 53 mutants run with a harness that checked each file changed and restored it from a byte-for-byte backup. `git status --short` ended empty.

**Coordinator, re-run** (in the worktree at 11e9c89):
- `npm run verify`: kit tests, ruff passed, pytest `30 passed, 1 skipped`: matches the reviewer and the implementer.
- `npm run check:intent`: PASS: matches.
- Mutant F3 (no data): `31 skipped`, survives: matches. F3 (`MOVIELENS_DIR` = real data): `31 passed`, survives: matches.
- Mutants D1b, D2, D3: each `30 passed, 1 skipped`, survive: match. Files restored by copy; `git status --short` clean.

Taken on trust: the implementer's note that subtasks 1 and 2 share a commit (pytest exits 5 with no tests); that the JS mutants were killed by the intended `CORE_CODE`/`BUDGETED` tests (exit codes only); that `uv` resolves the project's own toolchain.

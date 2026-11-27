<!-- generated-by: movie-recommender/build-plan@0.3.0 -->
# §1 plan — Finish the project scaffolding: verify, lint, architecture, layout

Intent: [intent.md](intent.md) · Spec: [spec.md](spec.md)

Approved before any code exists. If the plan turns out wrong mid-execution,
stop, fix the plan, and re-approve — don't push through.

## Goal

Make `npm run verify` cover the Python side (ruff + pytest) next to the kit
tests, remove the hardcoded data path behind one `config.data_dir()`, enforce
the pure-core / I/O layering with a tested import checker, and set the kit's
`CORE_CODE`, size budget, review-policy paths, `setup:worktree` and the docs
(`CLAUDE.md`, `docs/architecture.md`, tutor-brief banner) for the Python
stack. That is every outcome bullet of the intent, and B1–B16 of the spec.

## Risks

- **Kit tests that assume the old `CORE_CODE` / `BUDGETED`.** Existing
  `scripts/*.test.mjs` may use fixtures like `src/foo.ts`. Narrowing the
  patterns can turn them red. Fix the fixtures (use a `.py` product path), never
  weaken an assertion; say so in Progress.
- **Tests that pass whatever the code does.** The architecture checker must be
  tested with violating snippets (AC5), and `data_dir()` tests must assert the
  exact returned path, not just "is a Path".
- **Windows paths.** `data_dir()` default is built with `pathlib`; the test
  compares `Path` parts, not a string with `/`. `npm run` scripts run under
  `cmd`, so `&&` chaining is used, not `;`.
- **`needs_data` skip hiding a failure.** The skip reason must be explicit and
  the marker must not skip when the data exists (AC2 checks both).
- **Reviewed-tier files.** `REVIEW-POLICY.md` and
  `scripts/intent-check-lib.mjs` are edited; the review escalates (spec
  Assumptions). Keep those diffs minimal.
- **Ruff finds issues in the existing `data.py`** (quote style, spacing at
  most; `E`,`F`,`I`,`B`,`UP`). Fix the code; add no `noqa` and no ignore.
- **Stale line citations** in the section below: re-check at launch.

## Verified against the codebase

Re-read on `main` at `d0f7f9d`:

- `package.json:17` — `"verify": "npm run test:kit"`; no `lint:py`, `test:py`
  or `setup:worktree` scripts.
- `scripts/spawn-intent.mjs:74` — `const SETUP_COMMAND = 'npm run setup:worktree --if-present';`
  so defining the script is enough; spawn runs it.
- `scripts/intent-check-lib.mjs:154` — `export const CORE_CODE = [/^src\//];`;
  `:157` `isCoreCode` is **not exported**; `CORE_CODE` is, so its test uses the
  regex array directly.
- `scripts/size-budget-lib.mjs:30` — `BUDGETED = [/^(src|scripts|server|tools|lib|app)\/.+\.(…|py|…)$/]`;
  `:41` `isBudgeted` is exported; `:33` `BUDGET_EXCLUDE` stays.
- `scripts/size-baseline.json` — `{}`.
- `src/movie_recommender/data.py:7,15,19` — three occurrences of an absolute
  `c:/users/eric/src/movie-recommender/data/ml-100k/...` path in `load_ratings`
  and `load_items` (`u.data`, `u.genre`, `u.item`); `data.py` has its own
  `main()` at `:32`.
- `src/movie_recommender/__init__.py` — a `main()` printing a greeting;
  `pyproject.toml` has `movie-recommender = "movie_recommender:main"`.
- `pyproject.toml` — `requires-python = ">=3.12"`, dependencies torch, numpy,
  pandas, matplotlib; `[dependency-groups] dev = ["pytest>=9.2.0"]`; no
  `[tool.ruff]` / `[tool.pytest.ini_options]`.
- `tests/` is empty. `notes/` is empty (untracked by git).
- `.gitignore` — has `data/`, `.venv`, `__pycache__/`; lacks `.ruff_cache/`,
  `.pytest_cache/`, `checkpoints/`.
- `CLAUDE.md:10-13` — "Read `docs/tutor-brief.md` … Eric types the code
  himself and the tutor brief sets the working rules for it. The implementer
  agents below run only when Eric asks for them."; "## Architecture" says
  "None yet."
- `REVIEW-POLICY.md:29-30` path-table rows; `:44-46` Prerequisites sentence
  ("any `src/` change before then is reviewed as Reviewed"); the Live checks
  rule 1 says "§1 adds the product's entry points … until then this rule names
  nothing".
- `README.md:3-8` — still says "the repository holds only the process kit".
- `docs/architecture.md` principles 1 and 2 are `<§1: …>` placeholders.

## Where this goes

- **Modules touched:** `src/movie_recommender/data.py` (paths only),
  `scripts/intent-check-lib.mjs` (`CORE_CODE`),
  `scripts/size-budget-lib.mjs` (`BUDGETED`), their two test files,
  `scripts/size-baseline.json`, `package.json`, `pyproject.toml`,
  `.gitignore`, `CLAUDE.md`, `README.md`, `REVIEW-POLICY.md`,
  `docs/architecture.md`, `docs/tutor-brief.md`, `PROGRESS.md`; any existing
  kit test fixture the narrowing turns red.
- **New modules:**
  - `src/movie_recommender/config.py` — resolves the MovieLens data directory
    (B5); the bottom layer.
  - `tests/test_config.py`, `tests/test_architecture.py`,
    `tests/test_data_present.py`, `tests/conftest.py` — tests and the
    `needs_data` skip logic.
  - `tests/architecture_check.py` — the pure function that checks imports of
    a module source against the layer table (B9). Lives in `tests/` because it
    is tooling for the suite, not product code; not budgeted, not core.
  - `notes/.gitkeep`.
- **Why there:** `config.py` is the single source of truth for the path
  (principle 4) and sits below everything (principle 2). The checker is a pure
  function (principle 9), kept out of `src/` so the product has no dev-only
  code. The layer table is written in `docs/architecture.md` (principles 1 and
  2, principle 12) and the checker holds a copy of the module names; a test
  asserts that every module named in the table matches the doc's list so the
  two cannot drift (principle 4).
- **Budget lines:** None.

## Subtasks

Each ends with `npm run verify` green and a commit `§1: <what>`.

1. **Python tooling.** Add `ruff` to the dev group (`uv add --dev ruff`;
   updates `uv.lock`); add `[tool.ruff]` (line length 100, select
   `E,F,I,B,UP`) and `[tool.pytest.ini_options]` (`testpaths`, `needs_data`
   marker) to `pyproject.toml`; add `lint:py`, `test:py`, `setup:worktree`
   and the new `verify` to `package.json`; extend `.gitignore`; add
   `notes/.gitkeep`. Fix whatever ruff reports in `data.py` (no
   suppressions). A first trivial test is not needed: pytest with no tests
   exits 5, so subtask 2 lands in the same commit as the first test, or the
   `test:py` script tolerates exit 5 **only until subtask 2**; choose the
   first, i.e. combine 1 and 2 if verify cannot be green in between.
2. **`config.data_dir()`** (B5) and `tests/test_config.py` (AC3) first, then
   point `data.py` at it (B6) and add `tests/test_architecture.py::test_no_absolute_paths` (AC4).
3. **`needs_data` marker** (B4): `tests/conftest.py` skip logic using
   `data_dir()`, `tests/test_data_present.py` asserting 100,000 lines in
   `u.data`, and a test of the skip logic itself with `MOVIELENS_DIR` pointing
   at `tmp_path` (AC2).
4. **Architecture checker and rules** (B8, B9): `tests/architecture_check.py`
   plus `tests/test_architecture.py` (AC5); write principles 1 and 2 in
   `docs/architecture.md` and the doc/checker consistency test.
5. **Kit narrowing** (B11, B12): edit `CORE_CODE` and `BUDGETED`; tests in the
   two kit test files (AC6, AC7); repair any fixtures the narrowing breaks;
   `npm run size:baseline -- --write`.
6. **Policy and docs** (B14–B16): `REVIEW-POLICY.md`, `CLAUDE.md` (Commands,
   overview, Architecture), `README.md` (replace "holds only the process kit"
   with the current state and the new scripts), `docs/tutor-brief.md` banner,
   `PROGRESS.md` line.
7. **End-to-end check of B1/AC1:** with `npm run verify`, plant a failing test
   and then a ruff violation in a scratch copy (restore by copy), record the
   outputs in Progress. Do not leave planted files.

## Tests

| Behaviour | Test that fails if the line is mutated |
| --- | --- |
| B5 env var wins | `test_config`: set `MOVIELENS_DIR=<tmp>`; assert result equals it |
| B5 unset → default | `test_config`: unset; assert `parts[-2:] == ("data","ml-100k")` and the repo root contains `pyproject.toml` |
| B5 empty string → default | `test_config`: set to `""`; assert default |
| B5 no I/O | `test_config`: point at a non-existent dir; no exception |
| B6 no absolute path | `test_no_absolute_paths`: regex on `src/**/*.py` for `[A-Za-z]:[/\\]`; also a test of the regex on a violating string |
| B4 skip logic | `test_conftest_skip`: with `MOVIELENS_DIR=tmp_path` a `needs_data` item is skipped with the stated reason; with a tmp dir holding an empty `u.data` it is not |
| B8/B9 each rule | `test_architecture`: one violating snippet per rule (pure imports `pathlib`; pure imports `data`; `config` imports project module; `data` imports `train`; `torch.load` in pure core) each yields a violation, a compliant snippet yields none, and the real tree yields none |
| doc/checker consistency | `test_architecture`: module names in `architecture.md` layer list equal the checker's table |
| B11 | `intent-check-lib.test.mjs`: `CORE_CODE` matches `src/movie_recommender/data.py`, not `__init__.py`, `tests/test_x.py`, `scripts/x.mjs` |
| B12 | `size-budget-lib.test.mjs`: `isBudgeted` true for `src/movie_recommender/x.py`, false for `scripts/x.mjs`, `tests/test_x.py` |
| B1 order and exit | subtask 7 manual plant, outputs in Progress and re-run by the reviewer |

Network and model calls: none. No test reads real data except the
`needs_data` one.

## Validation

- `npm run verify` green (kit tests + ruff + pytest, in that order).
- `npm run check:intent` — expected PASS; a ROUTE about core code without a
  test change is not expected since tests land with each subtask.
- `npm run size:baseline` shows no drift.
- `git check-ignore` of the AC10 paths.
- Live check: none for the behaviour (no runtime path exists yet; the paths
  B14 names point at modules created later). The owner runs `npm run verify`
  once from the main checkout after the merge. `REVIEW-POLICY.md` is edited,
  so the review escalates and the owner reads the diff.

## Assumptions I made

- `uv run` is available on the owner's PATH (`uv 0.13.10` at
  `~/.local/bin`); `npm run` scripts invoke `uv run` directly.
- A `.python-version` file is not added (spec I1).
- The checker's layer table names modules that do not exist yet (`rerank`,
  `model`, …); it only checks files that exist.
- `ruff` version is pinned by `uv.lock`; the reason for the new dependency is
  one tool for lint and import order with no plugins (principle 7).
- Subtask 1 and 2 may merge into one commit if verify cannot pass with zero
  tests.

## Progress

<!-- The implementer appends here, one entry per phase: date, commits, what
shipped, test counts, anything that diverged from the plan. Nothing above
this line is the implementer's to edit. -->

### 2026-11-27 — all seven subtasks

Commits: `e0fa684` (subtasks 1-3: tooling, `config.data_dir`, `needs_data`),
`21f9fc4` (4: architecture checker and doc layer list), `5a8b864` (5: kit
narrowing and fixture repair), `9d7bf3f` (6: policy and docs), plus the final
bookkeeping commit.

Shipped: ruff (dev group) and pytest config in `pyproject.toml`; `lint:py`,
`test:py`, `setup:worktree` and the three-step `verify`; `config.data_dir()`
with `data.py` using it; `tests/conftest.py` skip logic with a subprocess test
of skip and no-skip; `tests/architecture_check.py` (pure `ast` checker) and
`tests/test_architecture.py`; principles 1 and 2 in `docs/architecture.md`
with a `Modules (layer X): ...` list the doc/checker test parses;
`CORE_CODE`, `BUDGETED`; REVIEW-POLICY, CLAUDE.md, README, tutor-brief banner,
PROGRESS line; `.gitignore`, `notes/.gitkeep`.

Tests: pytest 30 passed, 1 skipped without data (31 passed with
`MOVIELENS_DIR` at the main checkout's data, 100,000 lines asserted); kit
tests 373 pass.

Subtask 7 (plant, run, remove): a failing pytest test planted in `tests/` ->
`npm run verify` exit 1 after the 373 kit tests ran; an unused import (F401)
planted in `tests/` -> exit 1 at `lint:py`, pytest never started. Planted
files removed, `git status` clean.

Divergences:
- Subtasks 1 and 2 are one commit (pytest with no tests exits 5).
- Kit fixtures repaired, assertions unchanged in meaning: `size-budget-lib.test.mjs`
  and `check-intent.test.mjs` now use `src/movie_recommender/*.py` paths (and
  the end-to-end branch adds `tests/test_big.py`, since core code now routes
  without a test change); `intent-check-lib.test.mjs` and `deliver.test.mjs`
  use a `src/movie_recommender/*.py` core path. The old `isBudgeted` examples
  for ts/go/scripts files became "not budgeted" cases.
- Architecture rule detail: `config` may import `os`/`pathlib` (it owns paths);
  the I/O and torch.save/load bans apply to the pure core only. `data` importing
  `train` is rejected because the I/O layer may import only config and the pure
  core. A module in `src/movie_recommender/` that is not in the layer table
  fails the test (`__init__.py` excepted).
- `tests/conftest.py` relies on `addopts = "-p pytester"` in `pyproject.toml`
  for the skip-logic test (pytester plugin).
- `data.py`: the unused `Series` import was dropped (F401) and the file was
  reformatted for ruff; loading logic is unchanged.

### 2026-11-27 — round 1 rework

Commits: `30024cd` (F3), `4a7534d` (D1b/D2/D3), `eee122a` (comment), plus
this bookkeeping commit.

- F3: `TEST_BODY` now has an unmarked test; the skip test asserts
  `passed=1, skipped=1`, the run test `passed=2`. Divergence from the brief:
  that alone did not fail the suite, because the mutant `if True:` also skips
  the guard tests and pytest exits 0 on an all-skipped run. `tests/conftest.py`
  now ends with a guard that raises `UsageError` when any non-`needs_data`
  test got a skip marker.
- D1b/D2/D3: `tests/test_data_paths.py` writes tiny synthetic `u.data`,
  `u.genre`, `u.item` (latin-1, 24 fields) to `tmp_path`, sets `MOVIELENS_DIR`
  and asserts both loaders return those rows.
- LOW: the comment in `tests/architecture_check.py` names the pure layer.

Mutants (backup by copy, restored by copy, full `uv run pytest`):
F3 without data: exit 4, UsageError listing the wrongly skipped tests; F3 with
`MOVIELENS_DIR` at real data: `test_conftest_skip.py::test_skipped_when_data_absent`
fails; D1b, D2, D3: `test_data_paths.py::test_loaders_read_from_data_dir`
fails (FileNotFoundError). Tests: 31 passed, 1 skipped without data.

### 2026-11-27 — round 2 rework

Commits: `0b05df6` (conftest guard and pytester cases), plus this bookkeeping
commit.

- `tests/conftest.py`: `needs_data` detection uses
  `item.get_closest_marker("needs_data")` in both the hook and the guard. The
  guard flags only a non-`needs_data` item carrying a `skip` marker whose
  reason is the hook's `SKIP_REASON`, so an author's `skip(reason="other")`
  stays legal (option (a)).
- `tests/test_conftest_skip.py`: new pytester cases for the guard firing
  (exit `USAGE_ERROR` and message), an author skip with another reason (exit
  OK, passed 1 skipped 1), and a directory named `needs_data` holding an
  unmarked test (not skipped).

Mutants (backup by copy, restored by copy, full `uv run pytest`, run without
data and with `MOVIELENS_DIR` at the main checkout's data); all killed:
G3 (`raise` -> `pass`), G4 (`if False:`), G5 (`skipif`), G6 (`and False`):
`test_conftest_skip.py::test_guard_fires_when_an_unmarked_test_carries_the_hook_skip`
fails in both settings. F3 (`if True:`): without data the guard raises
`UsageError` (exit 4); with data `test_skipped_when_data_absent` fails.
Extra: the old `"needs_data" in item.keywords` fails
`test_a_node_named_needs_data_is_not_a_data_test`.
Tests: 34 passed, 1 skipped without data.

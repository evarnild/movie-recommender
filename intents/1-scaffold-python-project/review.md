<!-- generated-by: movie-recommender/review@0.3.0 -->
# §1 review — Finish the project scaffolding: verify, lint, architecture, layout

verdict: escalate
tier: reviewed
reviewed-commit: 5952561bf2c8c65ca0be4ee38479779941a3b377
round: 3
sampled: no
run: auto
live-check: owed

Tier set by input 1, the paths: the branch diff (`main...HEAD`) edits
`REVIEW-POLICY.md` and `scripts/intent-check-lib.mjs`, Reviewed by path.
`review_tier:` is empty. No CRITICAL or HIGH finding this round, so input 3
adds nothing. No finding needs rework, so the verdict is `escalate` and the
owner reads the diff. `npm run sdlc:scan -- --sample-due auto --exclude 1`:
`sampled: no`. `konmari: skip` in `metadata.yml` is the owner's choice and not
a finding; the KonMari step did not run.

## Passes
| # | Pass | Result |
| --- | --- | --- |
| 1 | Intent and plan match | pass. The rework commits after `a6f1aaa` touch only `tests/conftest.py`, `tests/test_conftest_skip.py` and intent files. The change implements option (a), which the owner chose. |
| 2 | Type check | pass. The only error is the owed live check, which is the owner's to clear. |
| 3 | Behaviour against the spec | pass. B4 holds: a `needs_data` test (function, class or module marker) is skipped with "MovieLens 100K not found" when there is no data, runs when there is data, and unmarked tests always run. AC1–AC10 stand as in rounds 1 and 2. |
| 4 | Tests prove the behaviour | pass, with one LOW item. 17 of 19 mutants killed, including G3, G4, G5, G6 and F3. E1 and E2 survive: each is equivalent on its own, but each leaves the guard blind (LOW below). |
| 5 | Conventions (`CLAUDE.md`) | pass |
| 6 | Numbers in prose | pass. Progress says "34 passed, 1 skipped without data" and that G3–G6 and F3 are killed in both settings; reproduced. Kit count 373 reproduced. |
| 7 | Documentation | pass |
| 8 | Guardrails and hygiene | pass. Ruff clean, no new dependency, no secret, no data in fixtures. |
| 9 | Repository-specific footguns | pass (list is empty) |
| 10 | Architecture | pass. The rework adds no module. |

## Type check
```
> movie-recommender@0.0.0 check:intent
> node scripts/check-intent.mjs

type-check: FAIL (intent 1, feature)
  error: A live check is owed and not recorded. Do the steps in intents/1-scaffold-python-project/review.md → ## Live check, then set live_checked: <date> in intents/1-scaffold-python-project/metadata.yml.
  note:  26 file(s), 742 line(s) changed outside intents/.
exit: 1
```
The only error is the live check marked owed since round 1: the owner's to clear, not rework.

## Findings
- **LOW** `tests/conftest.py:11,22`: the guard only works while line 11 keeps its exact form. It recognises the hook's skip by `kwargs.get("reason") == SKIP_REASON` on a `skip` marker. Two harmless-looking rewrites of line 11 leave it blind: E1 `pytest.mark.skip(reason=SKIP_REASON)` → `pytest.mark.skip(SKIP_REASON)`, and E2 → `pytest.mark.skipif(True, reason=SKIP_REASON)`. Each survives alone (equivalent), but E1+F3 and E2+F3 each give `35 skipped`, exit 0, without data, which is the failure the guard exists to stop. Cause: `test_guard_fires_when_an_unmarked_test_carries_the_hook_skip` checks against a hand-written copy of the marker, not the hook's own marker object. Worth a look: have the hook record the node ids it skips and the guard check that each carries `needs_data`, or compare `m is skip.mark`, and add a case driven by the hook's real marker. Not rework: the shipped behaviour is correct.
- **LOW** `tests/conftest.py:22`: an author's own `@pytest.mark.skip(reason="MovieLens 100K not found")` on an unmarked test triggers the guard (`no tests ran`, exit 4 without data). This is option (a) as chosen; the message blames the "needs_data skip logic", which is misleading in that case. Worth a look.
- **LOW** carried from rounds 1 and 2, Worth a look, no rework: `tests/test_architecture.py:67` uses `glob` where it should use `rglob`; checker mutants A15, A17, A22 are equivalent or near-equivalent; stale comments in `scripts/spawn-intent.mjs:8` and `scripts/size-budget-lib.mjs:24-26`.

### Mutants
All in `tests/conftest.py`, each run against the full `uv run pytest`, without data and with `MOVIELENS_DIR` at the main checkout's data.

Surviving (equivalent alone): E1 `:11` `pytest.mark.skip(reason=SKIP_REASON)` → `pytest.mark.skip(SKIP_REASON)`; E2 `:11` → `pytest.mark.skipif(True, reason=SKIP_REASON)`. Both exit 0 in both modes. Double mutants (not one-line) E1+F3 and E2+F3: `35 skipped`, exit 0, without data.

Killed (17): F3 `:13` → `if True:` (exit 4 without data; with data 3 pytester tests fail); H1–H4 (`:13`, `:14`); G6 `:21` → `True`/`False`; G7 (`not` dropped); G8 (`and` → `or`); G9 (`any(...)` → `True`); G10 (`==` → `!=`); G5 `:22` `iter_markers("skip")` → `"skipif"`; G11 (`"reason"` → `"reasons"`); G12 (`any` → `all`); G4 `:24` `if False:`; G3 `:25` `raise` → `pass`; E3 `:9-10` early `return` → `pass`.

### Earlier findings: resolution
- Round 2 **MEDIUM** (guard broke legitimate skips, untested): resolved with option (a), the owner's choice. A probe ran an author `skip(reason="not yet")`, a bare `skip`, `skip("positional other")`, `skipif(True, ...)` and runtime `pytest.skip()` alongside guarded `needs_data` class and module: green, exit 0.
- Round 2 **LOW** (a node *named* `needs_data` matched the keyword): resolved; detection uses `get_closest_marker`, proven by `test_a_node_named_needs_data_is_not_a_data_test`.
- Round 2 **LOW** carried (`glob` vs `rglob`, A15, A17, A22, stale comments): still open, Worth a look.
- Round 1 **HIGH** F3, D1b, D2, D3 and **LOW** `architecture_check.py:25`: resolved in round 2; F3 re-killed this round.

## Not checked
- The Node kit tests did not run per mutant; the rework touches no `scripts/` file. `npm run verify` ran once on the unmutated tree, exit 0.
- Mutant kills were read from pytest's exit code, not through the `npm run verify` `&&` chain.
- The guard with `-k`, `--deselect` or `xfail`.
- POSIX/LF line endings (`test_data_paths.py` writes with `write_text`): Windows only.
- Round-1 items not re-run: AC8 in a fresh worktree, ruff config P2 and P3, JS mutants J1–J6. The rework did not touch them.
- Rebase onto `main`: the branch is behind by §2–§9 intent bookkeeping and `intents/_templates/metadata.yml`; no conflict expected, none tried.

## Live check
- owed: `REVIEW-POLICY.md` → "Live checks" rule 1. The branch diff touches `src/movie_recommender/data.py`, which has `def main()` and `if __name__ == "__main__":`.
- steps (PowerShell):
  1. `cd C:\Users\eric\src\movie-recommender-wt\1-scaffold-python-project`, then `$env:MOVIELENS_DIR = "C:\Users\eric\src\movie-recommender\data\ml-100k"`, then `uv run python -m movie_recommender.data`.
  2. In that shell, run `npm run verify`.
  3. `Remove-Item Env:MOVIELENS_DIR`, then `uv run python -m movie_recommender.data` again, then `npm run verify` again.
- you should see:
  1. The first five rating rows, `196 242 3 881250949` through `166 346 1 886397596`, under `user_id item_id rating timestamp`.
  2. The kit tests (`pass 373`), `All checks passed!`, then `35 passed` with nothing skipped.
  3. A `FileNotFoundError` naming `...\1-scaffold-python-project\data\ml-100k\u.data` (no `c:/users/...` path), then verify ending with `34 passed, 1 skipped`.

## Verified myself vs. taken on trust
Verified by the reviewer at `5952561`: `npm run verify` exit 0 (kit 373 pass, ruff clean, pytest `34 passed, 1 skipped`); with real data `35 passed`; `check:intent` FAIL only for the owed live check; the rework diff `a6f1aaa..HEAD` read line by line; 19 single and 2 double mutants run with a harness that backed up `tests/conftest.py` byte for byte and restored it; a legitimate-skip probe in a scratch directory outside the repo; `main` untouched, no remote.

**Coordinator, re-run** (worktree at `5952561`, `git status --short` clean after):
- `npm run verify`: kit tests, ruff clean, pytest `34 passed, 1 skipped`: matches the reviewer and the implementer.
- `npm run check:intent`: FAIL only for the owed live check: matches.
- E1 and E2: each `34 passed, 1 skipped`, survive: match.
- G3, G4, G5: each `1 failed, 33 passed, 1 skipped`, killed: match. G6 and F3 without data: `no tests ran` (UsageError), killed; F3 with data: `3 failed, 32 passed`; G3 with data: `1 failed, 34 passed`: match.

Taken on trust: that `uv` resolves the project's own toolchain; the Progress claim that the old `"needs_data" in item.keywords` fails the named-node test (the probe covers the new behaviour); the round-1 items not re-run.

# Round 2 (history)


- verdict: rework
- tier: reviewed
- reviewed-commit: a6f1aaadbc01681f1aeb58934e4db504526610cf
- round: 2
- sampled: no
- run: auto
- live-check: owed

Tier set by input 1, the paths: the diff edits `REVIEW-POLICY.md` and
`scripts/intent-check-lib.mjs`, Reviewed by path. `review_tier:` is empty. No
CRITICAL or HIGH finding this round. The reviewer's draft said `escalate`; one
finding is a "Needs decision:", and `REVIEW-POLICY.md` → "The report" gives
that the verdict `rework` (an auto run stops for the owner on it).
`npm run sdlc:scan -- --sample-due auto --exclude 1`: `sampled: no`.

### Passes
| # | Pass | Result |
| --- | --- | --- |
| 1 | Intent and plan match | pass. The extra guard in `tests/conftest.py` is a divergence recorded in Progress. |
| 2 | Type check | pass. The only error is the owed live check, which is the owner's to clear. |
| 3 | Behaviour against the spec | pass. B4 and B6 are now proven. AC1–AC10 stand as in round 1. |
| 4 | Tests prove the behaviour | findings (1). F3, D1b, D2, D3 killed. Guard mutants G3, G4, G5, G6 survive. |
| 5 | Conventions (`CLAUDE.md`) | pass |
| 6 | Numbers in prose | pass |
| 7 | Documentation | pass |
| 8 | Guardrails and hygiene | pass |
| 9 | Repository-specific footguns | findings (1), MEDIUM (same as pass 4) |
| 10 | Architecture | pass |

### Type check
```
type-check: FAIL (intent 1, feature)
  error: A live check is owed and not recorded. Do the steps in intents/1-scaffold-python-project/review.md → ## Live check, then set live_checked: <date> in intents/1-scaffold-python-project/metadata.yml.
  note:  26 file(s), 697 line(s) changed outside intents/.
```
The only error is the owed live check set by round 1: the owner's to clear, not rework.

### Findings
- **MEDIUM** `tests/conftest.py:17-23`: the new guard breaks legitimate skips, and nothing tests the guard itself.
  - The guard raises `UsageError` for any test outside `needs_data` that carries a `skip` marker, including one an author wrote on purpose. A scratch probe with `@pytest.mark.skip(reason="not yet")` printed `needs_data skip logic skipped other tests: [...]`, `no tests ran`, exit 4 without data (`32 passed, 3 skipped` with data). So a future `@pytest.mark.skip` turns `npm run verify` red in every spawned worktree (no `data/`) while the main checkout stays green, and the message blames the `needs_data` logic. `skipif` and `pytest.skip()` are not affected.
  - The guard does not hide a failure (it fails loudly, exit 4).
  - Its own lines are unproven: G3, G4, G5, G6 survive in both modes because the guard never fires in the real suite.
  - It is narrow: adding `skipif` instead of `skip` to unmarked items (F3b, additive) gets past it (`32 skipped`, exit 0, without data).
  - **Needs decision:** how the guard tells its own skip from an author's. (a) Flag only the markers this hook added: `any(m.kwargs.get("reason") == SKIP_REASON for m in item.iter_markers("skip"))`, or compare identity with `skip.mark`. (b) Replace the marker inspection with an outcome check, for example fail the session when no unmarked test ran. (c) Keep the guard as written and accept that `@pytest.mark.skip` is banned in this repo, written down in `CLAUDE.md` → Conventions. Whichever is chosen, add a pytester case that proves the guard fires (G3, G4, G6 die), and for (a) or (c) a case showing how an author's `@pytest.mark.skip(reason="other")` behaves.
- **LOW** `tests/conftest.py:13,20`: `"needs_data" in item.keywords` also matches a node *name* `needs_data` (keywords include parent node names). Nothing like that exists today. Worth a look: `item.get_closest_marker("needs_data")`.
- **LOW** carried from round 1, Worth a look, no rework: `tests/test_architecture.py:67` uses `glob`, not `rglob`; checker survivors A15, A17, A22 are equivalent or near-equivalent; stale comments in `scripts/spawn-intent.mjs:8` and `scripts/size-budget-lib.mjs:24-26`.

Surviving mutants (each run alone, with and without `MOVIELENS_DIR`, all exit 0): G3 `tests/conftest.py:23` the `raise pytest.UsageError(...)` line → `pass`; G4 `:22` `if wrongly_skipped:` → `if False:`; G5 `:20` `get_closest_marker("skip")` → `get_closest_marker("skipif")`; G6 `:20` `... and item.get_closest_marker("skip")` → `... and False`. Not a one-line mutant: F3b (above).

Killed: F3 (exit 4 without data; with data `test_skipped_when_data_absent` fails), D1b, D2, D3 (`test_data_paths.py::test_loaders_read_from_data_dir`, `FileNotFoundError`, both modes), G1, G2, F5.

### Round 1 findings: resolution
- **HIGH** F3 `tests/conftest.py:13`: resolved (unmarked test, assertions, guard); the guard brings the MEDIUM above.
- **HIGH** D1b, D2, D3 `data.py:9,19,24`: resolved by `tests/test_data_paths.py`.
- **LOW** `tests/architecture_check.py:25` comment: resolved.
- **LOW** `glob` vs `rglob`, A15/A17/A22, stale comments: open, Worth a look.

### Not checked
- The Node kit tests did not run per mutant; the rework touches no `scripts/` file. `npm run verify` ran once on the unmutated tree.
- F3's kill was read from pytest's exit code 4, not through the `npm run verify` `&&` chain.
- POSIX: `test_data_paths.py` writes with `write_text` (CRLF on Windows); LF was not run.
- `load_items`/`load_ratings` loading logic beyond path wiring: §2's.
- The guard with `-k`, `--deselect`, `xfail` and class- or module-level `needs_data` markers.
- Round-1 items not re-run (AC8 in a fresh worktree, ruff config P2/P3, JS mutants J1–J6): the rework did not touch them.
- Rebase onto current `main` (the branch is behind the §2 and §3 bookkeeping commits).

### Live check
- owed: `REVIEW-POLICY.md` → "Live checks" rule 1. The diff touches `src/movie_recommender/data.py`, which has `def main()` and `if __name__ == "__main__":`.
- steps (PowerShell):
  1. `cd C:\Users\eric\src\movie-recommender-wt\1-scaffold-python-project`, then `$env:MOVIELENS_DIR = "C:\Users\eric\src\movie-recommender\data\ml-100k"`, then `uv run python -m movie_recommender.data`
  2. In that shell, `npm run verify`
  3. `Remove-Item Env:MOVIELENS_DIR`, then `uv run python -m movie_recommender.data` again, then `npm run verify` again
- you should see:
  1. The first five rating rows, `196 242 3 881250949` through `166 346 1 886397596`, under `user_id item_id rating timestamp`.
  2. The kit tests (`pass 373`), `All checks passed!`, then `32 passed` with nothing skipped.
  3. A `FileNotFoundError` naming `...\1-scaffold-python-project\data\ml-100k\u.data` (no `c:/users/...` path), then verify ending with `31 passed, 1 skipped`.

### Verified myself vs. taken on trust
Verified by the reviewer at `a6f1aaa`: `npm run verify` exit 0 (kit 373 pass, ruff clean, pytest `31 passed, 1 skipped`); with real data `32 passed`; `check:intent` FAIL only for the owed live check; the rework diff `11e9c89..HEAD` touches only `tests/conftest.py`, `tests/test_conftest_skip.py`, the new `tests/test_data_paths.py`, one comment in `tests/architecture_check.py` and intent files; 12 mutants run with a harness that checked each change and restored byte-for-byte; the legitimate-skip probe (file created and deleted); the live-check commands run as evidence only.

**Coordinator, re-run** (worktree at `a6f1aaa`, `git status --short` clean after):
- `npm run verify`: kit tests, ruff clean, pytest `31 passed, 1 skipped`: matches the reviewer and the implementer.
- `npm run check:intent`: FAIL only for the owed live check: matches.
- G3, G4, G5, G6: each `31 passed, 1 skipped`, survive: match the reviewer.

Taken on trust: that `uv` resolves the project's own toolchain; the round-1 items not re-run.

# Round 1 (history)


- verdict: rework
- tier: reviewed
- reviewed-commit: 11e9c891328de1d1e4f56e3cf5c60ff74e3dc61b
- round: 1
- sampled: no
- run: auto
- live-check: owed

Tier set by input 1, the paths: the diff edits `REVIEW-POLICY.md` and
`scripts/intent-check-lib.mjs`, which are Reviewed by path. Input 3 (two HIGH
findings) would also escalate it. `review_tier:` in metadata is empty.
`npm run sdlc:scan -- --sample-due auto --exclude 1`: `sampled: no`.

### Passes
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

### Type check
```
> movie-recommender@0.0.0 check:intent
> node scripts/check-intent.mjs

type-check: PASS (intent 1, feature)
  note:  25 file(s), 655 line(s) changed outside intents/.
exit: 0
```

### Findings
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

### Not checked
- **AC8 in a fresh worktree:** `npm run setup:worktree` ran (exit 0) only in the existing, already-synced worktree. B2's "no network once synced" was not tested offline.
- **Ruff configuration:** `select` and `line-length` in `pyproject.toml` have no test (P2 and P3 survive); checked by reading and by `ruff check` passing.
- **`package.json` scripts:** the `verify` chain, `lint:py` and `test:py` are proven only by the AC1 manual plants, not by an automated test (per spec).
- **Mutant runs:** Python mutants ran `uv run ruff check src tests` plus the full `uv run pytest`, not the Node kit tests. JS mutants ran the full `node --test "scripts/*.test.mjs"`; their kill was read from the exit code, not from the failing test's name.
- **Platform:** Windows only. POSIX behaviour of `&&` in npm scripts and of `Path(__file__).parents[2]` was not run.
- **`data.py` loaders end to end:** `python -m movie_recommender.data` ran once; `load_items` (`u.genre`, `u.item`) was not run.
- **`docs/sdlc-grid.md`** still describes the pre-§1 state; it is generated by `/grid`, so it is not judged here.
- **Branch position:** the branch is behind `main` (bookkeeping commits for §2 and §3). Rebase conflicts were not checked.

### Live check
- owed: `REVIEW-POLICY.md` → "Live checks" rule 1, as this branch writes it: "any `__main__.py` or module with a `main()` entry point". The diff touches `src/movie_recommender/data.py`, which has `def main()` and `if __name__ == "__main__":`. The plan's Validation says "Live check: none", but that predates the rule this change adds.
- steps (PowerShell):
  1. `cd C:\Users\eric\src\movie-recommender-wt\1-scaffold-python-project`, then `$env:MOVIELENS_DIR = "C:\Users\eric\src\movie-recommender\data\ml-100k"`, then `uv run python -m movie_recommender.data`
  2. In that shell, `npm run verify`
  3. `Remove-Item Env:MOVIELENS_DIR`, then `uv run python -m movie_recommender.data` again
- you should see:
  1. The first five rating rows, `196 242 3 881250949` through `166 346 1 886397596`, under `user_id item_id rating timestamp`.
  2. The kit tests, then `All checks passed!`, then `31 passed` with nothing skipped.
  3. A `FileNotFoundError` naming `...\1-scaffold-python-project\data\ml-100k\u.data` (the default resolves to the repo's `data/ml-100k`, with no `c:/users/...` path).

### Verified myself vs. taken on trust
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

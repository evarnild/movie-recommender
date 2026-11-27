<!-- generated-by: movie-recommender/review@0.3.0 -->
# §3 review — Step 2: time-based train/validation/test split

verdict: rework
tier: reviewed
reviewed-commit: 8bc15b0f8899a8267dcfafcf0f9efeb65971c464
round: 1
sampled: no
run: auto
live-check: owed

Tier: the paths (`src/movie_recommender/split.py`, `explore.py`, `tests/**`,
`notes/**`) set Attested; `review_tier:` is empty. Input 3 (a HIGH finding)
raises it to **Reviewed**, so after the rework the owner reads the diff.
`npm run sdlc:scan -- --sample-due auto --exclude 3`: `sampled: no`.
`konmari: skip` is the owner's choice and not a finding. The judgment is
against the spec as amended on 2026-11-27 (B3, AC10: train holds at least
`ceil(train_frac × n)` rows, train plus validation at least
`ceil((train_frac + val_frac) × n)`; validation and test can be smaller).

## Passes
| # | Pass | Result |
| --- | --- | --- |
| 1 | Intent and plan match | pass. Every change is in plan subtasks 1–5, no unplanned scope. The only edit to the existing `test_explore.py` is the import line; the existing cases are unchanged and green. |
| 2 | Type check | pass |
| 3 | Behaviour against the spec | findings (1): the AC10 test asserts more than the amended AC10 |
| 4 | Tests prove the behaviour | findings (4): 13 non-equivalent survivors without data, of which 3 also survive with real data (list below) |
| 5 | Conventions | pass. No model calls or network; fixtures synthetic; `MOVIELENS_DIR` monkeypatched to tmp in the explore tests. |
| 6 | Numbers in prose | findings (2): a false float claim (`split.py:24`, `test_split.py:79`) and "never smaller" (`split.py:36`). Everything in `notes/split.md` and the plan's Progress reproduces. |
| 7 | Documentation | findings (1): README does not document `--split` |
| 8 | Guardrails and hygiene | pass. Ruff green, no new dependency, `notes/split.md` holds aggregate counts only. |
| 9 | Repository-specific footguns | pass (the list is empty) |
| 10 | Architecture | pass, with one LOW: the wiring `render_split_markdown(s, evaluation_set(s.val, s.train), evaluation_set(s.test, s.train))` is repeated in `explore.main`, the `test_explore.py` fixture and `test_split_real.py` (principle 5). Principles 1, 3, 4, 9, 11 hold: `split` is pure, the CLI stays in `explore`, `RELEVANT_MIN_RATING` has one home, the I1–I4 comments are present. |

## Type check
```
> movie-recommender@0.0.0 check:intent
> node scripts/check-intent.mjs

type-check: PASS (intent 3, feature)
  note:  6 file(s), 561 line(s) changed outside intents/.
```
exit 0

## Findings
- **HIGH** `tests/test_split.py:77-81`, `src/movie_recommender/split.py:24-25`: the test that should prove exact cut arithmetic does not, and the number it quotes is false. In Python `0.7 * 10 == 7.0`, not `7.000000000000001`, so `test_float_just_over_integer_is_exact` passes with plain floats. Mutant S41a (`split.py:41`, `Fraction(str(train_frac)), Fraction(str(val_frac))` → `train_frac, val_frac`) survives the full suite, with and without data. The reviewer searched n = 1..100 for single fractions 0.1–0.9 and for 0.8+0.1, 0.7+0.2, 0.6+0.2, 0.7+0.1, 0.6+0.3: none differ; only 0.1 + 0.2 does (`(0.1+0.2)*10 = 3.0000000000000004`). **Needs rework:** use `time_split(make(list(range(10))), train_frac=0.1, val_frac=0.2)` and expect `(1, 2, 7)` (floats give `(1, 3, 6)`); correct both comments to that example. Mutant to re-run: S41a.
- **MEDIUM** `tests/test_split_real.py:25-31`: the test does not assert exactly the amended AC10. It also asserts `len(split.test) >= 10_000`, which holds only because the 3 rows tied at `t_val` end at position 89,999 (test = 10,000 exactly); amended B3 does not guarantee it. The comment "train and test keep their share" is false in general, and "(spec AC10 says 'each'; see plan Progress)" is stale after the amendment. **Needs rework:** delete line 30 and rewrite the comment to the amended B3/AC10.
- **MEDIUM** `src/movie_recommender/split.py:36`: the I1 docstring says "Periods can therefore be slightly larger than requested, never smaller." Amended B3 says validation and test can be smaller (the real data gives validation 9,997). **Needs rework:** say that train, and train plus validation, are at least their requested share, and that validation and test can be smaller.
- **MEDIUM** `src/movie_recommender/explore.py:24-25`: the parameterised marker validation is untested with non-default markers. Mutants X22 (`begin in text, end in text` → `BEGIN in text, END in text`) and X23 (`text.count(begin) > 1 or text.count(end) > 1` → the `BEGIN`/`END` constants) survive the full suite, with and without data. Under X22 a file holding only split markers would get a second split block appended, and broken split markers would not raise. **Needs rework:** add tests to `test_explore.py`: `main(["--split", "--write", f])` on a file containing only `SPLIT_BEGIN\nOLD\nSPLIT_END\n` replaces the block (exact expected text), and `splice_block` with split markers raises on a lone `SPLIT_BEGIN` and on a doubled `SPLIT_BEGIN`. Mutants to re-run: X22, X23.
- **MEDIUM** `tests/test_split.py:170-219` and `121-139`: two kinds of mutant are killed only by the `needs_data` test, so `npm run verify` in any checkout without `data/` (every spawned worktree) passes them. AC8 render test: its fixture yields `2` for most counts, so a pure render mutant that prints a row's neighbour survives (S129 `split.py:129`, S130, S132–S138 `split.py:130-138`, S151 `split.py:152` Validation/Test tables swapped). AC7 fixture: each cold item appears exactly once, so S111 (`split.py:111`, `period.loc[item_cold, "item_idx"].nunique()` → `item_cold.sum()`) survives (the plan's "Counts that look right by coincidence" risk). **Needs rework:** give the AC8 fixture distinct values for the nine counts and different validation and test values (for example reuse the AC7 `PERIOD`/`TRAIN` shape inside the split fixture, or assert `_eval_table` on the AC7 EvalSet); add a second row for one cold item in the AC7 fixture (keeping all nine counts distinct) and update the hand-computed values. Mutants to re-run without `MOVIELENS_DIR`: S111, S129, S130, S132–S138, S151.
- **LOW** `tests/test_split.py:93-99`: B4 says the message names the error; the boundary cases `train_frac=1.0` and `val_frac=0.0` are not tested, so S38a (`split.py:38`, `0 < train_frac < 1` → `0 < train_frac <= 1`) and S38b (`0 < val_frac < 1` → `0 <= val_frac < 1`) survive (they still raise, with the wrong message). **Needs rework:** add `({"train_frac": 1.0}, "fractions must be in")` and `({"val_frac": 0.0}, "fractions must be in")` to the parametrisation. Mutants to re-run: S38a, S38b.
- **LOW** `README.md:19`: the new `--split` mode is not documented. **Needs rework:** add `uv run python -m movie_recommender.explore --split --write notes/split.md   # time split and cold-start counts into notes/split.md`.
- **LOW** `tests/test_split.py:52`: `test_ties_at_both_cuts` has a tie only at `t_train`; `t_val = 14` is a single row, so the plan's "a tied timestamp at t_val stays in val" has no positive case. No plausible mutant survives because of it (S54b and S55 are killed). Worth a look: add a second row at timestamp 14 and assert val = [14, 14].
- Nit, no action: the split wiring is repeated three times (pass 10 LOW); a `split_report(ratings)` helper in `split.py` would give it one home.

### Mutation results (pass 4)
Each mutant ran the full `uv run pytest`, without data and with `MOVIELENS_DIR=<main>/data/ml-100k`; the reviewer's harness asserted the file changed and restored it from a byte copy.
- Killed in both modes: `split.py` S26a/b (cut −1, ceil), S38c/d, S41b (Fraction without str), S42, S45, S48, S50, S53, S54a/b, S55, S58, S63, S91–S94, S97–S99, S103, S107–S110, S112–S115, S120, S131, S143, S149, S150; `explore.py` X18, X21, X21b, X30, X31, X33, X41, X55, X55b, X58, X60, X63, X66.
- Survived in both modes (must be killed): S41a, S38a, S38b, X22, X23.
- Survived without data, killed with data (must be killed): S111, S129, S130, S132–S138, S151.
- Equivalent or unspecified, not findings: S100 (`split.py:100`, drop `.reset_index(drop=True)`: the index is unspecified), S102 (`split.py:102`, drop `np.sort` on `users`: `relevant` is already sorted), X24 (`explore.py:26`, error-message wording).

## Not checked
- `--split` on a file with broken split markers: no test, and not run by hand (see the X22/X23 finding).
- Pandas version sensitivity beyond the installed `uv.lock` versions.
- The CLI's stdout on Windows is CRLF (`print`); compared with `--strip-trailing-cr` only. `--write` output is LF and a test checks it.
- §4's plan names `Split`/`EvalSet` fields from the spec; checked against this code only by a grep showing the names match.
- The interpretation paragraph's wording quality beyond its numbers: the owner reviews it.

## Live check
- owed: rule 1, because `src/movie_recommender/explore.py` has a `main()` entry point and gained the `--split` mode.
- steps (PowerShell), in `C:\Users\eric\src\movie-recommender-wt\3-time-split` after the rework, or in the main checkout after the merge:
  1. `$env:MOVIELENS_DIR = "C:\Users\eric\src\movie-recommender\data\ml-100k"` (skip in the main checkout, which has `data/`).
  2. `uv run python -m movie_recommender.explore --split`. Compare the printed block with the block between `<!-- split:begin -->` and `<!-- split:end -->` in `notes/split.md`.
  3. `Copy-Item notes\split.md $env:TEMP\split-check.md`, then `uv run python -m movie_recommender.explore --split --write $env:TEMP\split-check.md`. Open the copy.
  4. `uv run python -m movie_recommender.explore` with no flag.
- you should see:
  1. Step 2: the tables identical to `notes/split.md`. Train 80,003 (1997-09-20 to 1998-03-07), Validation 9,997 (1998-03-07 to 1998-03-31), Test 10,000 (1998-03-31 to 1998-04-22), summing to 100,000. Validation: 116 of 197 users not in train and 69 users scored; Test: 97 of 166 and 52.
  2. Step 3: the copy unchanged; the hand-written text and the `## What this means` paragraph intact, and no `explore:` markers.
  3. Step 4: the §2 data summary, the same as the block in `notes/data.md`, with no split tables.

## Verified myself vs. taken on trust
Verified by the reviewer in the worktree at `8bc15b0` (nothing checked out): `npm run verify` exit 0 (kit tests, ruff, pytest `107 passed, 6 skipped`); `npm run check:intent` PASS; `sdlc:scan` `sampled: no`; with `MOVIELENS_DIR` at the real data (read-only) `uv run pytest -q` `113 passed`; `explore --split` equals the `notes/split.md` block; an independent pure-Python count on the raw `u.data` (no pandas, no project code): n = 100,000, periods 80,003 / 9,997 / 10,000 (4 rows tie at `t_train`, 3 at `t_val`), UTC date ranges match, validation 9,997 ratings, 197 users, 116 cold, 1,200 items, 21 cold, 8,481 cold ratings, 5,674 rated ≥ 4, 4,900 dropped, 12 without relevant, 69 scored; test 10,000, 166, 97, 1,343, 48, 8,656, 5,629, 4,832, 17, 52. All match the block, and every number in the interpretation paragraph is in the block. The AC7 counts recomputed by hand (13, 5, 7, 2, 3, 6, 8, 4, 1) are distinct and match the test. 69 mutants (52 on `split.py`, 17 on `explore.py`). The branch is 7 ahead of and 9 behind `main` (`main`'s extra commits touch only `intents/4-*` and `intents/5-*`); no remote.

**Coordinator, re-run** (worktree at `8bc15b0`, `git status --short` clean after):
- `npm run verify`: kit tests, ruff clean, `107 passed, 6 skipped`: matches the reviewer and the implementer.
- `npm run check:intent`: PASS: matches.
- S41a, S38a, S38b, X22, X23: each survives without data (`107 passed, 6 skipped`) and with real data (`113 passed`): match.
- S111, S129, S130, S132, S133, S134, S135, S136, S137, S138, S151: each survives without data (`107 passed, 6 skipped`): match.

Taken on trust: that the amendment commit's B3/AC10 text is the owner's approved wording; the kit tests' own coverage.

Housekeeping: the reviewer briefly wrote `run.py` and `split.json` into the shared `C:\Users\eric\AppData\Local\Temp\mut\` before moving them to its scratchpad; that folder held other sessions' files and a `run.py` of another session may have been overwritten. Not part of this repo.

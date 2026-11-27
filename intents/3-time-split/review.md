<!-- generated-by: movie-recommender/review@0.3.0 -->
# §3 review — Step 2: time-based train/validation/test split

verdict: escalate
tier: reviewed
reviewed-commit: 4f11da701e728c4dc4d552feec5e984b5e9c82c9
round: 3
sampled: no
run: auto
live-check: owed

Tier: the paths (`src/movie_recommender/split.py`, `explore.py`, `tests/**`,
`notes/**`, `README.md`) set Attested, and `review_tier:` is empty. Round 1's
HIGH finding (input 3) raised the tier to **Reviewed**; it stays Reviewed
because a tier is never lowered. `npm run sdlc:scan -- --sample-due auto
--exclude 3`: `sampled: no`. `konmari: skip` is the owner's choice, not a
finding. The judgment is against the spec as the owner amended it on
2026-11-27 (B3, AC10). No finding needs rework and the tier is Reviewed, so the
verdict is `escalate`: the owner reads the diff.

Since round 2 (`939d126..4f11da7`) only intent files changed: `git diff
939d126..HEAD --stat` lists `intents/3-time-split/metadata.yml`
(`auto_round: 2` → `3`), `plan.md` (2 lines in `## Progress`, below the
marker) and `review.md` (the round-2 report); the same diff restricted to
`src tests README.md notes` is empty. Round 2's mutation results (31 code
mutants, 0 survivors) therefore still stand.

## Passes
| # | Pass | Result |
| --- | --- | --- |
| 1 | Intent and plan match | pass (unchanged since round 2). `354f2ce` touches only the round-1 rework entry in `plan.md` Progress. |
| 2 | Type check | pass. The only error is the owed live check (below). |
| 3 | Behaviour against the spec | pass (unchanged since round 2). With `MOVIELENS_DIR` at the real data (read-only), `uv run pytest -q` gives `119 passed`, AC10 as amended and AC11 included. |
| 4 | Tests prove the behaviour | pass (unchanged since round 2): all 31 code mutants killed without data. The exact S41a mutant (`split.py:43`, `Fraction(str(train_frac)), Fraction(str(val_frac))` → `train_frac, val_frac`) was re-run on the full suite without `MOVIELENS_DIR`: `1 failed, 112 passed, 6 skipped`, the failure is `test_float_just_over_integer_is_exact`. |
| 5 | Conventions | pass (unchanged since round 2). No model calls or network; fixtures synthetic. |
| 6 | Numbers in prose | pass. The round-1 rework entry in `plan.md:199` now names S41a's killing test as `test_float_just_over_integer_is_exact`, which the S41a run confirms; its "113 passed, 6 skipped" reproduces under `npm run verify`. |
| 7 | Documentation | pass (unchanged since round 2). `README.md` documents `--split`. |
| 8 | Guardrails and hygiene | pass. A strict UTF-8 decode of all 43 files in `intents/*/*.md`, `src/**`, `tests/**`, `README.md` and `notes/*.md` gives 0 failures; `plan.md:196` reads `§3: rework r1: …` in valid UTF-8. Ruff green inside `npm run verify`. No new dependency, no secrets, no user data. |
| 9 | Repository-specific footguns | pass (the list is empty) |
| 10 | Architecture | pass (unchanged since round 2). Round 1's nit (split wiring repeated three times) stands, no action. |

## Type check
```
> movie-recommender@0.0.0 check:intent
> node scripts/check-intent.mjs

type-check: FAIL (intent 3, feature)
  error: A live check is owed and not recorded. Do the steps in intents/3-time-split/review.md → ## Live check, then set live_checked: <date> in intents/3-time-split/metadata.yml.
  note:  7 file(s), 655 line(s) changed outside intents/.
```
exit 1. The only error is the owed live check: the owner's to clear, not rework.

## Findings
- **LOW** (carried from round 2, Worth a look; the owner's documents above the Progress marker, so any edit is a "Needs decision:"): text the amendment did not cover now reads stale: `plan.md:34` ("`0.8 × 10 = 8.000000000000002`-style surprises"), `plan.md:148` (the AC10 row still says "shares ≥ 80/10/10"), `spec.md:104-105` (I1: "slightly larger than 80/10/10"), `spec.md:193` ("may exceed 80/10/10"). The amended B3 and AC10 govern and the code follows them. Not a rework trigger; tidy if the owner edits the spec or plan again.

Surviving mutants: none. No mutant is owed to a rework.

### Earlier findings: resolution
- Round 2 **LOW** `plan.md:196,198` (stray `0xA7` byte; wrong killing test for S41a): resolved in `354f2ce`. The file decodes as UTF-8, and the entry names `test_float_just_over_integer_is_exact`, which the S41a re-run confirms.
- Round 2 **LOW** stale 80/10/10 wording above the Progress marker (Worth a look): still open, the owner's choice.
- Round 1 findings (HIGH float test and false claim; MEDIUM AC10 over-assertion, "never smaller" docstring, non-default markers, render/AC7 mutants; LOW fraction boundaries, README `--split`, tie at `t_val`): all resolved in round 2, code unchanged since. Nit (split wiring repeated): unchanged, no action.

## Not checked
- The round-2 mutants other than S41a were not re-run: no code or test changed since `939d126`.
- S100, S102 and X24 (equivalent or unspecified in round 1) were not re-run.
- Mutants were not run with `MOVIELENS_DIR` (killing them without data is the stronger condition).
- Pandas versions other than the one pinned in `uv.lock`; the CLI's stdout on Windows (CRLF from `print`).
- The wording of the interpretation paragraph in `notes/split.md`, which is the owner's to read.
- §4's use of the `Split`/`EvalSet` field names (nothing changed them).

## Live check
- owed: rule 1. `src/movie_recommender/explore.py` has a `main()` entry point and gained the `--split` mode.
- steps (PowerShell), in `C:\Users\eric\src\movie-recommender-wt\3-time-split`, or in the main checkout after the merge:
  1. `$env:MOVIELENS_DIR = "C:\Users\eric\src\movie-recommender\data\ml-100k"` (skip in the main checkout, which has `data/`).
  2. `uv run python -m movie_recommender.explore --split`. Compare the printed block with the block between `<!-- split:begin -->` and `<!-- split:end -->` in `notes/split.md`.
  3. `Copy-Item notes\split.md $env:TEMP\split-check.md`, then `uv run python -m movie_recommender.explore --split --write $env:TEMP\split-check.md`. Open the copy.
  4. `uv run python -m movie_recommender.explore` with no flag.
- you should see:
  1. Step 2: tables identical to `notes/split.md`: Train 80,003 (1997-09-20 to 1998-03-07), Validation 9,997 (1998-03-07 to 1998-03-31), Test 10,000 (1998-03-31 to 1998-04-22), summing to 100,000; Validation: 116 of 197 users not in train, 69 scored; Test: 97 of 166 not in train, 52 scored.
  2. Step 3: the copy unchanged; the hand-written text and the `## What this means` paragraph intact, and no `explore:` markers.
  3. Step 4: the §2 data summary, the same as the block in `notes/data.md`, with no split tables.

## Verified myself vs. taken on trust
Verified by the reviewer in the worktree at `4f11da7`: the diff since round 2 touches only intent files; `npm run verify` exit 0 (kit tests, ruff, pytest `113 passed, 6 skipped`); `npm run check:intent` FAIL only for the owed live check; `sdlc:scan` `sampled: no`; `uv run pytest -q` with the real data `119 passed`; strict UTF-8 decode of 43 files, 0 failures; the S41a mutant killed as above, file restored and compared; `metadata.yml` `status: in-review`; the branch has no remote, is not in `main`, and `main`'s head carries only §4/§5 commits.

**Coordinator, re-run** (worktree at `4f11da7`, `git status --short` clean after):
- `git diff --stat 939d126..HEAD -- src tests README.md notes`: empty: matches.
- `npm run verify`: kit tests, ruff clean, `113 passed, 6 skipped`: matches the reviewer and the implementer.
- `npm run check:intent`: FAIL only for the owed live check: matches.
- S41a (`split.py:43`): `1 failed, 112 passed, 6 skipped`, killed by `test_float_just_over_integer_is_exact`: matches.
- Strict UTF-8 decode of every `intents/*/*.md` in the worktree: 0 failures: matches.

Taken on trust: that the amended B3/AC10 text is the owner's approved wording; round 2's other 30 mutants and 4 tautology checks (not repeated: code and tests are byte-identical since `939d126`); round 1's pure-Python recount of the real data (`notes/split.md` and the code are unchanged and AC11 passed); the kit tests' own coverage.

# Round 2 (history)


- verdict: rework
- tier: reviewed
- reviewed-commit: 939d126f4c7e43b79351a946f92fea3ef5c79266
- round: 2
- sampled: no
- run: auto
- live-check: owed

Tier: the paths (`src/movie_recommender/split.py`, `explore.py`, `tests/**`,
`notes/**`, `README.md`) set Attested, and `review_tier:` is empty. Round 1's
HIGH finding (input 3) raised the tier to **Reviewed**, and it stays there:
nothing lowers a tier. `npm run sdlc:scan -- --sample-due auto --exclude 3`:
`sampled: no`. `konmari: skip` is the owner's choice, not a finding. The
judgment is against the spec as amended on 2026-11-27 (B3, AC10). The only
open item is one LOW, documentation-only finding in `plan.md` `## Progress`;
it is a "Needs rework:" and so gives the verdict `rework`. Every round-1 code
and test finding is fixed, and no mutant survived this round.

The rework is `8bc15b0..939d126`. Code and tests changed only in `773ba38`
(`README.md`, `split.py` comments and docstring, `tests/test_explore.py`,
`tests/test_split.py`, `tests/test_split_real.py`); `939080d` (the Progress
entry), `939d126` (`auto_round: 2`) and `a9dc79a` (the round-1 `review.md`)
touch only intent files.

### Passes
| # | Pass | Result |
| --- | --- | --- |
| 1 | Intent and plan match | pass. Every change in `773ba38` maps to a round-1 finding. `split.py` changed only in its comment and docstring (lines 24-25, 36-38). Nothing outside the round-1 findings changed. |
| 2 | Type check | pass. The only error is the owed live check (below). |
| 3 | Behaviour against the spec | pass. AC10 (`tests/test_split_real.py:18-29`) now asserts exactly the amended text: sum 100,000, strict order at both cuts, `train >= 80_000`, `train + val >= 90_000`. The `test >= 10_000` line is gone. AC7 counts checked by hand. |
| 4 | Tests prove the behaviour | pass. All 15 round-1 survivors are killed without data, each by a named test. 31 mutants were run in total, 0 survivors. |
| 5 | Conventions | pass. No model calls or network; fixtures synthetic. |
| 6 | Numbers in prose | findings (1): the round-1 Progress entry names the wrong killing test for S41a. Every number in the code and test comments reproduces. |
| 7 | Documentation | pass. `README.md:20` documents `--split --write notes/split.md`. |
| 8 | Guardrails and hygiene | findings (1): `plan.md:196` holds a raw `0xA7` byte, so the file is not valid UTF-8. Ruff is green inside `npm run verify`. No new dependency, no secrets, no user data. |
| 9 | Repository-specific footguns | pass (the list is empty) |
| 10 | Architecture | pass. The rework adds no production code. The new render test builds `Split(...)` directly. Round 1's nit (split wiring repeated three times) stands, no action. |

### Type check
```
> movie-recommender@0.0.0 check:intent
> node scripts/check-intent.mjs

type-check: FAIL (intent 3, feature)
  error: A live check is owed and not recorded. Do the steps in intents/3-time-split/review.md → ## Live check, then set live_checked: <date> in intents/3-time-split/metadata.yml.
  note:  7 file(s), 655 line(s) changed outside intents/.
```
exit 1. The only error is the owed live check, which is the owner's to clear and not a rework finding.

### Findings
- **LOW** `intents/3-time-split/plan.md:196,198` (Progress, round-1 rework entry): two errors in the implementer's entry. Line 196 has a lone Latin-1 byte `0xA7` where `§` should be, so a strict UTF-8 decode of the file fails (position 11507). Line 198 says S41a was first caught by `test_checkpoint_sizes_order_and_partition`; it was not: under the exact S41a mutant the full suite gives `1 failed, 112 passed, 6 skipped` and the one failure is `test_float_just_over_integer_is_exact` (in Python `0.8 + 0.1 == 0.9`, so floats do not change the checkpoint test). **Needs rework:** in that entry, replace the `0xA7` byte with UTF-8 `§`, and change "S41a test_checkpoint_sizes_order_and_partition" to "S41a test_float_just_over_integer_is_exact". Both lines are below the Progress marker. No mutant re-run is needed.
- **LOW** (Worth a look; the owner's documents, above the Progress marker, so any edit is a "Needs decision:"): text not covered by the amendment that now reads stale or false: `plan.md:34` ("`0.8 × 10 = 8.000000000000002`-style surprises"; Python gives `0.8*10 == 8.0`), `plan.md:148` (the Tests table still says "shares ≥ 80/10/10" for AC10), `spec.md:104-105` (I1: "the periods can be slightly larger than 80/10/10"), `spec.md:193` ("may exceed 80/10/10"). The amended B3 and AC10 govern and the code follows them. Tidy these if the owner touches the spec or plan again; not a rework trigger.

#### Mutation results (pass 4)
One mutant at a time, applied as a byte-level single-line replacement, each running the full `uv run pytest -q` with `MOVIELENS_DIR` removed; the file was restored from a byte copy and compared.

| Mutant | Target | Result | Killed by |
| --- | --- | --- | --- |
| S41a | `split.py:43`, `Fraction(str(train_frac)), Fraction(str(val_frac))` → `train_frac, val_frac` | killed | `test_float_just_over_integer_is_exact` |
| S38a | `split.py:40`, `0 < train_frac < 1` → `<= 1` | killed | `test_bad_fractions[train_frac=1.0]` |
| S38b | `split.py:40`, `0 < val_frac` → `0 <= val_frac` | killed | `test_bad_fractions[val_frac=0.0]` |
| X22 | `explore.py:24`, `begin in text, end in text` → `BEGIN …, END …` | killed | `test_split_write_replaces_block_in_file_with_only_split_markers`, `test_broken_split_markers_raise[lone]` |
| X23 | `explore.py:25`, `text.count(begin/end)` → `BEGIN`/`END` | killed | `test_broken_split_markers_raise[doubled]` |
| S111 | `split.py:113`, `period.loc[item_cold, "item_idx"].nunique()` → `item_cold.sum()` | killed | `test_counts_each_on_its_own_line`, `test_render_with_distinct_counts_per_period` |
| extra | `split.py:112`, `user_cold` nunique → `.sum()` | killed | same two tests |
| S129–S138 | the per-row swaps on lines 131-140, each field replaced by its next and its previous neighbour (19 mutants) | all killed | `test_render_with_distinct_counts_per_period`, and `test_render_split_markdown_exact` for 7 of them |
| S151 | `split.py:154`, three forms (arguments swapped, titles swapped, Test table from `val_eval`) | all killed | `test_render_with_distinct_counts_per_period` |
| extra | `split.py:56`, `stamp <= t_val` → `< t_val` | killed | 9 tests, including `test_ties_at_both_cuts` |

Surviving mutants: **none.** Round 1's equivalent or unspecified mutants (S100, S102, X24) were not re-run (their lines did not change). Tautology checks on the new tests (each mutated and run alone with `-k`, each failed): TM1 `test_explore.py:136` (split markers dropped from `splice_block`), TM2 `test_explore.py:126` (`--split` dropped), TM3 `test_split.py:258` (test EvalSet built from `val`), TM4 `test_split.py:82` (0.7/0.2 with the same expectation: proves the assertion is live).

Hand checks: the AC7 fixture (`test_split.py:125-171`) recomputed row by row gives 16 ratings, 5 users, 7 items, 2 cold users, 3 cold items, 9 cold ratings, 8 rated ≥ 4, 4 dropped, 1 user without relevant: nine distinct values, matching the test; item 16 appears twice, which kills S111. The new render test (`test_split.py:229-296`) expected string checks out (counts 10 / 4 / 1 / 6 / 2 / 5 / 7 / 3 / 0 / 3; sizes 4 / 16 / 10 give 13.3% / 53.3% / 33.3%; date ranges 01-01..01-04, 01-05..01-20, 01-21..01-30). `test_ties_at_both_cuts`: 20 timestamps, sorted position 15 → 13 and position 17 → 14, train 17 rows, val `[14, 14]`, test `[15]`. The float claim in `split.py:24-25` and `test_split.py:80-81` is correct: `(0.1+0.2)*10 == 3.0000000000000004` ceils to 4 and gives (1, 3, 6), the exact code gives (1, 2, 7).

#### Round 1 findings: resolution
- **HIGH** float test and false claim: resolved (0.1/0.2 → (1, 2, 7); S41a killed without data).
- **MEDIUM** AC10 asserts more than the amended spec: resolved.
- **MEDIUM** "never smaller" docstring: resolved (`split.py:36-38`).
- **MEDIUM** non-default markers untested (X22, X23): resolved.
- **MEDIUM** render and AC7 mutants killed only with data (S111, S129–S138, S151): resolved.
- **LOW** fraction boundary cases (S38a, S38b): resolved. **LOW** README missing `--split`: resolved. **LOW** no positive tie at `t_val`: resolved.
- Nit (split wiring repeated): unchanged, no action.

### Not checked
- S100, S102 and X24 (equivalent or unspecified in round 1) were not re-run; their lines did not change.
- The mutants were not re-run with `MOVIELENS_DIR`; all were killed without data, the stronger condition.
- Pandas versions beyond the installed `uv.lock`; the CLI's stdout on Windows (CRLF from `print`).
- The wording of the `notes/split.md` interpretation paragraph (unchanged since round 1; the owner's to read).
- §4's use of the `Split`/`EvalSet` field names (nothing changed them this round).

### Live check
- owed: rule 1. `src/movie_recommender/explore.py` has a `main()` entry point and gained the `--split` mode.
- steps (PowerShell), in `C:\Users\eric\src\movie-recommender-wt\3-time-split`, or in the main checkout after the merge:
  1. `$env:MOVIELENS_DIR = "C:\Users\eric\src\movie-recommender\data\ml-100k"` (skip in the main checkout, which has `data/`).
  2. `uv run python -m movie_recommender.explore --split`. Compare the printed block with the block between `<!-- split:begin -->` and `<!-- split:end -->` in `notes/split.md`.
  3. `Copy-Item notes\split.md $env:TEMP\split-check.md`, then `uv run python -m movie_recommender.explore --split --write $env:TEMP\split-check.md`. Open the copy.
  4. `uv run python -m movie_recommender.explore` with no flag.
- you should see:
  1. Step 2: tables identical to `notes/split.md`. Train 80,003 (1997-09-20 to 1998-03-07), Validation 9,997 (1998-03-07 to 1998-03-31), Test 10,000 (1998-03-31 to 1998-04-22), summing to 100,000. Validation: 116 of 197 users not in train, 69 scored; Test: 97 of 166 not in train, 52 scored.
  2. Step 3: the copy unchanged; the hand-written text and the `## What this means` paragraph intact, and no `explore:` markers.
  3. Step 4: the §2 data summary, the same as the block in `notes/data.md`, with no split tables.

### Verified myself vs. taken on trust
Verified by the reviewer in the worktree at `939d126`: `npm run verify` exit 0 (kit tests, ruff, pytest `113 passed, 6 skipped`); `npm run check:intent` FAIL only for the owed live check; `sdlc:scan` `sampled: no`; with `MOVIELENS_DIR` at the real data (read-only) `uv run pytest -q` `119 passed` (AC10 as amended and AC11 included); the 31 code mutants and 4 test mutants above; a Python check of the float facts; a strict UTF-8 decode of every `intents/*/*.md`, `src`, `tests`, `README.md` and `notes/split.md`: only §3's `plan.md` fails. The branch has no remote and `main` is untouched by it; `main`'s new commits touch only `intents/4-*` and `intents/5-*`.

**Coordinator, re-run** (worktree at `939d126`, `git status --short` clean after):
- `npm run verify`: kit tests, ruff clean, `113 passed, 6 skipped`: matches the reviewer and the implementer.
- `npm run check:intent`: FAIL only for the owed live check: matches.
- S41a, S38a, S38b, X22, X23, S111, S129–S138 (the next-neighbour swap on each row of lines 131-140) and S151: each killed without `MOVIELENS_DIR` (`1 failed`), as the reviewer and the implementer report.

Taken on trust: that the amended B3/AC10 text is the owner's approved wording; round 1's independent pure-Python recount of the real data (not repeated: `notes/split.md` and the code that computes it are unchanged and AC11 passed); the kit tests' own coverage.

# Round 1 (history)


- verdict: rework
- tier: reviewed
- reviewed-commit: 8bc15b0f8899a8267dcfafcf0f9efeb65971c464
- round: 1
- sampled: no
- run: auto
- live-check: owed

Tier: the paths (`src/movie_recommender/split.py`, `explore.py`, `tests/**`,
`notes/**`) set Attested; `review_tier:` is empty. Input 3 (a HIGH finding)
raises it to **Reviewed**, so after the rework the owner reads the diff.
`npm run sdlc:scan -- --sample-due auto --exclude 3`: `sampled: no`.
`konmari: skip` is the owner's choice and not a finding. The judgment is
against the spec as amended on 2026-11-27 (B3, AC10: train holds at least
`ceil(train_frac × n)` rows, train plus validation at least
`ceil((train_frac + val_frac) × n)`; validation and test can be smaller).

### Passes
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

### Type check
```
> movie-recommender@0.0.0 check:intent
> node scripts/check-intent.mjs

type-check: PASS (intent 3, feature)
  note:  6 file(s), 561 line(s) changed outside intents/.
```
exit 0

### Findings
- **HIGH** `tests/test_split.py:77-81`, `src/movie_recommender/split.py:24-25`: the test that should prove exact cut arithmetic does not, and the number it quotes is false. In Python `0.7 * 10 == 7.0`, not `7.000000000000001`, so `test_float_just_over_integer_is_exact` passes with plain floats. Mutant S41a (`split.py:41`, `Fraction(str(train_frac)), Fraction(str(val_frac))` → `train_frac, val_frac`) survives the full suite, with and without data. The reviewer searched n = 1..100 for single fractions 0.1–0.9 and for 0.8+0.1, 0.7+0.2, 0.6+0.2, 0.7+0.1, 0.6+0.3: none differ; only 0.1 + 0.2 does (`(0.1+0.2)*10 = 3.0000000000000004`). **Needs rework:** use `time_split(make(list(range(10))), train_frac=0.1, val_frac=0.2)` and expect `(1, 2, 7)` (floats give `(1, 3, 6)`); correct both comments to that example. Mutant to re-run: S41a.
- **MEDIUM** `tests/test_split_real.py:25-31`: the test does not assert exactly the amended AC10. It also asserts `len(split.test) >= 10_000`, which holds only because the 3 rows tied at `t_val` end at position 89,999 (test = 10,000 exactly); amended B3 does not guarantee it. The comment "train and test keep their share" is false in general, and "(spec AC10 says 'each'; see plan Progress)" is stale after the amendment. **Needs rework:** delete line 30 and rewrite the comment to the amended B3/AC10.
- **MEDIUM** `src/movie_recommender/split.py:36`: the I1 docstring says "Periods can therefore be slightly larger than requested, never smaller." Amended B3 says validation and test can be smaller (the real data gives validation 9,997). **Needs rework:** say that train, and train plus validation, are at least their requested share, and that validation and test can be smaller.
- **MEDIUM** `src/movie_recommender/explore.py:24-25`: the parameterised marker validation is untested with non-default markers. Mutants X22 (`begin in text, end in text` → `BEGIN in text, END in text`) and X23 (`text.count(begin) > 1 or text.count(end) > 1` → the `BEGIN`/`END` constants) survive the full suite, with and without data. Under X22 a file holding only split markers would get a second split block appended, and broken split markers would not raise. **Needs rework:** add tests to `test_explore.py`: `main(["--split", "--write", f])` on a file containing only `SPLIT_BEGIN\nOLD\nSPLIT_END\n` replaces the block (exact expected text), and `splice_block` with split markers raises on a lone `SPLIT_BEGIN` and on a doubled `SPLIT_BEGIN`. Mutants to re-run: X22, X23.
- **MEDIUM** `tests/test_split.py:170-219` and `121-139`: two kinds of mutant are killed only by the `needs_data` test, so `npm run verify` in any checkout without `data/` (every spawned worktree) passes them. AC8 render test: its fixture yields `2` for most counts, so a pure render mutant that prints a row's neighbour survives (S129 `split.py:129`, S130, S132–S138 `split.py:130-138`, S151 `split.py:152` Validation/Test tables swapped). AC7 fixture: each cold item appears exactly once, so S111 (`split.py:111`, `period.loc[item_cold, "item_idx"].nunique()` → `item_cold.sum()`) survives (the plan's "Counts that look right by coincidence" risk). **Needs rework:** give the AC8 fixture distinct values for the nine counts and different validation and test values (for example reuse the AC7 `PERIOD`/`TRAIN` shape inside the split fixture, or assert `_eval_table` on the AC7 EvalSet); add a second row for one cold item in the AC7 fixture (keeping all nine counts distinct) and update the hand-computed values. Mutants to re-run without `MOVIELENS_DIR`: S111, S129, S130, S132–S138, S151.
- **LOW** `tests/test_split.py:93-99`: B4 says the message names the error; the boundary cases `train_frac=1.0` and `val_frac=0.0` are not tested, so S38a (`split.py:38`, `0 < train_frac < 1` → `0 < train_frac <= 1`) and S38b (`0 < val_frac < 1` → `0 <= val_frac < 1`) survive (they still raise, with the wrong message). **Needs rework:** add `({"train_frac": 1.0}, "fractions must be in")` and `({"val_frac": 0.0}, "fractions must be in")` to the parametrisation. Mutants to re-run: S38a, S38b.
- **LOW** `README.md:19`: the new `--split` mode is not documented. **Needs rework:** add `uv run python -m movie_recommender.explore --split --write notes/split.md   # time split and cold-start counts into notes/split.md`.
- **LOW** `tests/test_split.py:52`: `test_ties_at_both_cuts` has a tie only at `t_train`; `t_val = 14` is a single row, so the plan's "a tied timestamp at t_val stays in val" has no positive case. No plausible mutant survives because of it (S54b and S55 are killed). Worth a look: add a second row at timestamp 14 and assert val = [14, 14].
- Nit, no action: the split wiring is repeated three times (pass 10 LOW); a `split_report(ratings)` helper in `split.py` would give it one home.

#### Mutation results (pass 4)
Each mutant ran the full `uv run pytest`, without data and with `MOVIELENS_DIR=<main>/data/ml-100k`; the reviewer's harness asserted the file changed and restored it from a byte copy.
- Killed in both modes: `split.py` S26a/b (cut −1, ceil), S38c/d, S41b (Fraction without str), S42, S45, S48, S50, S53, S54a/b, S55, S58, S63, S91–S94, S97–S99, S103, S107–S110, S112–S115, S120, S131, S143, S149, S150; `explore.py` X18, X21, X21b, X30, X31, X33, X41, X55, X55b, X58, X60, X63, X66.
- Survived in both modes (must be killed): S41a, S38a, S38b, X22, X23.
- Survived without data, killed with data (must be killed): S111, S129, S130, S132–S138, S151.
- Equivalent or unspecified, not findings: S100 (`split.py:100`, drop `.reset_index(drop=True)`: the index is unspecified), S102 (`split.py:102`, drop `np.sort` on `users`: `relevant` is already sorted), X24 (`explore.py:26`, error-message wording).

### Not checked
- `--split` on a file with broken split markers: no test, and not run by hand (see the X22/X23 finding).
- Pandas version sensitivity beyond the installed `uv.lock` versions.
- The CLI's stdout on Windows is CRLF (`print`); compared with `--strip-trailing-cr` only. `--write` output is LF and a test checks it.
- §4's plan names `Split`/`EvalSet` fields from the spec; checked against this code only by a grep showing the names match.
- The interpretation paragraph's wording quality beyond its numbers: the owner reviews it.

### Live check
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

### Verified myself vs. taken on trust
Verified by the reviewer in the worktree at `8bc15b0` (nothing checked out): `npm run verify` exit 0 (kit tests, ruff, pytest `107 passed, 6 skipped`); `npm run check:intent` PASS; `sdlc:scan` `sampled: no`; with `MOVIELENS_DIR` at the real data (read-only) `uv run pytest -q` `113 passed`; `explore --split` equals the `notes/split.md` block; an independent pure-Python count on the raw `u.data` (no pandas, no project code): n = 100,000, periods 80,003 / 9,997 / 10,000 (4 rows tie at `t_train`, 3 at `t_val`), UTC date ranges match, validation 9,997 ratings, 197 users, 116 cold, 1,200 items, 21 cold, 8,481 cold ratings, 5,674 rated ≥ 4, 4,900 dropped, 12 without relevant, 69 scored; test 10,000, 166, 97, 1,343, 48, 8,656, 5,629, 4,832, 17, 52. All match the block, and every number in the interpretation paragraph is in the block. The AC7 counts recomputed by hand (13, 5, 7, 2, 3, 6, 8, 4, 1) are distinct and match the test. 69 mutants (52 on `split.py`, 17 on `explore.py`). The branch is 7 ahead of and 9 behind `main` (`main`'s extra commits touch only `intents/4-*` and `intents/5-*`); no remote.

**Coordinator, re-run** (worktree at `8bc15b0`, `git status --short` clean after):
- `npm run verify`: kit tests, ruff clean, `107 passed, 6 skipped`: matches the reviewer and the implementer.
- `npm run check:intent`: PASS: matches.
- S41a, S38a, S38b, X22, X23: each survives without data (`107 passed, 6 skipped`) and with real data (`113 passed`): match.
- S111, S129, S130, S132, S133, S134, S135, S136, S137, S138, S151: each survives without data (`107 passed, 6 skipped`): match.

Taken on trust: that the amendment commit's B3/AC10 text is the owner's approved wording; the kit tests' own coverage.

Housekeeping: the reviewer briefly wrote `run.py` and `split.json` into the shared `C:\Users\eric\AppData\Local\Temp\mut\` before moving them to its scratchpad; that folder held other sessions' files and a `run.py` of another session may have been overwritten. Not part of this repo.

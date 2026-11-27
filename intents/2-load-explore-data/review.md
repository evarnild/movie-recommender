<!-- generated-by: movie-recommender/review@0.3.0 -->
# §2 review — Step 1: load and explore MovieLens 100K

verdict: attest
tier: attested
reviewed-commit: 4d4aa35df5887064876add359befcc6039c4fb2a
round: 2
sampled: no
run: auto
live-check: owed

Tier set by input 1, the path table: the diff from `main` touches
`src/movie_recommender/**` and `tests/**`, which are Attested; `CLAUDE.md`,
`README.md`, `notes/**` and `docs/**` ask for no higher tier. `review_tier:` is
empty. No CRITICAL or HIGH finding, and no Not-checked item bears on user
output or data handling. `npm run sdlc:scan -- --sample-due auto --exclude 2`:
`sampled: no`. `konmari: skip` is the owner's choice and not a finding. The
recorded exception `("explore", "data")` stays by the owner's decision
(option (a)); its tightness was re-checked in pass 10.

## Passes
| # | Pass | Result |
| --- | --- | --- |
| 1 | Intent and plan match | pass. The rework (`ef2bc22`, `ab8a76b`) touches only what the round-1 findings named: the `CLAUDE.md` map, a `README.md` line, the `stats.py:54` comment, new tests in `test_data.py`, `test_explore.py`, `test_stats.py`, and `plan.md` Progress (below the marker). `900dbb1`, `580409d` (empty) and `4d4aa35` are metadata only. No code behaviour changed. |
| 2 | Type check | pass. FAIL, but the only error is the owed live check, which is the owner's to clear. |
| 3 | Behaviour against the spec | pass. B1–B13 and AC1–AC12 are unchanged since round 1. With real data: 86 passed, 0 skipped (AC11, AC12). |
| 4 | Tests prove the behaviour | pass. S10, D17, D38 (and per-column variants), E11 and E11b are killed by named tests. Mutating the new tests themselves makes them fail, so they are not tautological. |
| 5 | Conventions (`CLAUDE.md`) | pass |
| 6 | Numbers in prose | pass. The false float-ceil claim is gone everywhere. Progress numbers reproduce (83 passed, 3 skipped). |
| 7 | Documentation | findings (1, LOW, worth a look) |
| 8 | Guardrails and hygiene | pass. Ruff clean, no new dependency, synthetic fixtures only. |
| 9 | Repository-specific footguns | pass (the list is empty) |
| 10 | Architecture | pass. The exception `("explore", "data")` is still tight: A01, A02, A03 re-run and killed. `docs/architecture.md:87` records it and `CLAUDE.md` names it. |

## Type check
```
> movie-recommender@0.0.0 check:intent
> node scripts/check-intent.mjs

type-check: FAIL (intent 2, feature)
  error: A live check is owed and not recorded. Do the steps in intents/2-load-explore-data/review.md → ## Live check, then set live_checked: <date> in intents/2-load-explore-data/metadata.yml.
  note:  15 file(s), 867 line(s) changed outside intents/.
exit: 1
```
The only error is the owed live check (rule 1, `explore.main()`): the owner's to clear, not rework.

## Findings
- **LOW** `CLAUDE.md:159`: the pure-core bullet says the pure modules "never import `data`, `train` or `coldstart`". Now that `explore` is in the io layer the list leaves it out, while `docs/architecture.md:28` includes it ("`data`, `train`, `coldstart` or `explore`"). Not false (the checker enforces pure → {config, pure}) but incomplete. Worth a look: append `explore` to that list.
- Nits (no action): `plan.md:230` has a stray comma ("integer ceil, (exact for any n)"); `tests/test_data.py::test_error_non_integer_rating_dtype` now overlaps `test_error_float_ratings_column[rating]`.

### Mutants (this round)
Each ran against the full pytest suite without real data (the suite `verify` runs); the harness asserted the file changed and restored it from a byte copy.
- Killed, production (round-1 survivors): S10 `stats.py:65` `counts.get(r, 0)` → `get(r, 1)`, fails `test_rating_value_never_given_counts_zero`; D17 `data.py:85` integer check on `items["item_id"]` → `if False:`, fails `test_error_float_items_item_id`; D38 `data.py:82` `for column in _RATING_COLUMNS:` → `for column in ["rating"]:`, fails `test_error_float_ratings_column[user_id]`, `[item_id]`, `[timestamp]`; E11 `explore.py:38` `newline="\n"` removed, fails `test_write_creates_file_with_markers`.
- Killed, extra variants: D38a (`_RATING_COLUMNS[1:]`), D38b (`[:-1]`), D38c (all but `item_id`), D38d (`data.py:84` column name dropped from the message), D17b (`data.py:86` same), E11b (`newline="\r\n"`).
- Killed, test mutants (tautology checks): T1 and T2 (`.astype("float64")` removed in the two new float tests: DID NOT RAISE), T3 (S10 fixture given a rating of 2).
- Killed, exception tightness (`tests/architecture_check.py`): A01 (explore may import any target), A02 (any importer may import `data`), A03 (`ALLOWED_EXCEPTIONS = set()`).
- Survived: none that is non-equivalent. T4 (the new `b"\r\n"` assertion deleted) passes against correct code, as expected; it only shows the assertion is what kills E11. The round-1 equivalent survivors (D03, D04, D05, D07, D08, D10, D11, S05, S07, S08) are on unchanged lines and were not re-run; nor was D39 (message only).

### Round 1 findings: resolution
- **MEDIUM** io→io exception, Needs decision: decided by the owner, (a) keep as is. Still tight (A01–A03 killed); recorded in `docs/architecture.md:87` and named in `CLAUDE.md:164-165`.
- **MEDIUM** `CLAUDE.md` module map stale: resolved (`stats` under pure core, `explore` under io, the exception named); one small gap remains (this round's LOW).
- **MEDIUM** S10 survivor: resolved, killed by `test_rating_value_never_given_counts_zero`.
- **MEDIUM** D17 and D38 survivors: resolved, killed by `test_error_float_items_item_id` and `test_error_float_ratings_column[*]`.
- **LOW** false float-ceil claim: resolved in `stats.py:54`, `tests/test_stats.py:48` and the `plan.md` Progress line.
- **LOW** tie-test names over-claim: resolved; renamed to `test_top_decile_share_same_whichever_tied_item_is_taken` and `test_top_decile_share_with_tie_at_the_boundary`.
- **LOW** E11 survivor: resolved, killed by the new `b"\r\n"` assertion (`tests/test_explore.py:27`).
- **LOW** README missing the command: resolved (`README.md:19`).
- **LOW, no action** (additions in reach; D39 message only): unchanged.

## Not checked
- The mutants ran without real data, i.e. the suite `verify` runs; all were killed without it.
- Ruff and the kit tests were not run per mutant; the kit is unchanged by this diff.
- E11 and its test were seen on Windows only. On Linux, removing `newline="\n"` is equivalent and the new assertion passes either way.
- The round-1 equivalent mutants were not re-run (unchanged lines).
- `explore --write` was not run on the committed `notes/data.md` (to stay read-only); AC12 passed with real data instead.
- Integrity (checksums) of the real `data/ml-100k` files.
- Owner-facing runtime behaviour of `main()` (help text, a bad `--write` path, a missing data directory): what the live check covers.

## Live check
- owed: rule 1. `src/movie_recommender/explore.py` has a `main()` entry point (`python -m movie_recommender.explore`).
- steps (from the main checkout after the merge, or now in the worktree with `MOVIELENS_DIR=C:/Users/eric/src/movie-recommender/data/ml-100k`):
  1. `uv run python -m movie_recommender.explore`. You should see two Markdown tables: Users 943, Items 1,682, Ratings 100,000, Sparsity 93.70%, Items with no rating 0, "Share of ratings on the top 10% of items (169 items) | 42.9%"; and ratings 1–5 = 6,110 / 11,370 / 27,145 / 34,174 / 21,201 (6.1% / 11.4% / 27.1% / 34.2% / 21.2%).
  2. `uv run python -m movie_recommender.explore --write notes/data.md`, then `git status --short`. You should see no change to `notes/data.md`: the write is idempotent and the hand-written "Reading the numbers" paragraph survives.
  3. Copy `notes/data.md` to a scratch file, edit a word above the markers and type junk between them, then run `uv run python -m movie_recommender.explore --write <scratch file>`. Your edit above the markers is kept and the junk is replaced by the tables.
  4. `uv run python -m movie_recommender.explore --help` shows the usage with `--write`.

## Verified myself vs. taken on trust
Verified by the reviewer at `4d4aa35`: `npm run verify` exit 0 (kit 373/373, ruff clean, pytest 83 passed, 3 skipped); `npm run check:intent` exit 1 only for the owed live check; with `MOVIELENS_DIR` at the real data (read-only) 86 passed, 0 skipped, and `explore` printed 943 / 1,682 / 100,000, 93.70%, 0 unrated, 169 items 42.9% and 6,110 / 11,370 / 27,145 / 34,174 / 21,201; 19 mutants as listed; a repo-wide grep for the float-ceil claim finds only the Progress sentence saying it was removed and round 1's history; `git diff ce59d42..HEAD` scope as in pass 1; the branch has no remote and `main` is untouched by it.

**Coordinator, re-run** (worktree at `4d4aa35`, `git status --short` clean after):
- `npm run verify`: kit tests, ruff clean, `83 passed, 3 skipped`: matches the reviewer and the implementer.
- `npm run check:intent`: FAIL only for the owed live check: matches.
- S10: `1 failed, 82 passed, 3 skipped`, killed by `test_rating_value_never_given_counts_zero`: matches. D38: `3 failed, 80 passed, 3 skipped`, killed by `test_error_float_ratings_column[user_id|item_id|timestamp]`: matches. D17: `1 failed`, killed by `test_error_float_items_item_id`: matches. E11: `1 failed`, killed by `test_write_creates_file_with_markers`: matches.

Taken on trust: that the real MovieLens files are unmodified; that `metadata.yml`'s gate entries reflect what the owner said.

# Round 1 (history)


- verdict: rework
- tier: attested
- reviewed-commit: ce59d422d418aaea5a91f8f7e194483b8a5612db
- round: 1
- sampled: no
- run: auto
- live-check: owed

Tier set by input 1, the path table: `src/movie_recommender/**` and `tests/**`
are Attested. `review_tier:` is empty and there is no CRITICAL or HIGH
finding. `npm run sdlc:scan -- --sample-due auto --exclude 2`: `sampled: no`.
`konmari: skip` is the owner's choice and not a finding.

### Passes
| # | Pass | Result |
| --- | --- | --- |
| 1 | Intent and plan match | findings (1): the unplanned io→io exception (counted in pass 10). The other additions are within the spec's reach (Findings, LOW). |
| 2 | Type check | pass |
| 3 | Behaviour against the spec | pass. B1–B13 and AC1–AC12 are met in code and tests. AC11 and AC12 ran against the real data: 80 passed, 0 skipped. |
| 4 | Tests prove the behaviour | findings (4): 4 non-equivalent survivors plus 1 message-only survivor (D39). 10 more survivors are equivalent. |
| 5 | Conventions (`CLAUDE.md`) | pass |
| 6 | Numbers in prose | findings (1) |
| 7 | Documentation | findings (2) |
| 8 | Guardrails and hygiene | pass. Ruff green, no new dependency, synthetic fixtures, `notes/data.md` holds aggregates only. |
| 9 | Repository-specific footguns | pass (the list is empty) |
| 10 | Architecture | findings (1): Needs decision |

### Type check
```
> movie-recommender@0.0.0 check:intent
> node scripts/check-intent.mjs

type-check: PASS (intent 2, feature)
  note:  13 file(s), 836 line(s) changed outside intents/.
exit: 0
```

### Findings
- **MEDIUM** `tests/architecture_check.py:26`, `docs/architecture.md:87` (Recorded exceptions row): a new exception to principle 2. `explore` (io) imports `data` (io), which the layer table forbids. The plan's "Where this goes" does not include it; it appears only as a divergence in Progress. The implementation is tight: only the exact pair `("explore", "data")` is exempt, and mutants A01, A02, A03 (widen by importer, widen by target, empty the set) are killed. Policy (pass 10) makes any new exception a decision, and it is a real trade-off: the same need returns with `train`, which is io/orchestration and will import `data`, so one exception per entry point grows the table. **Needs decision:** choose one:
  - (a) keep the recorded exception as is;
  - (b) add a fourth layer above io, such as "entry"/"orchestration", with `explore` now and likely `train` later, allowed to import `config`, pure and io (a new layer under principle 12: edit the layer table, principle 2's "three layers" wording, and the checker);
  - (c) `explore` stops importing `data` (only by injecting the loader from a caller, which does not exist, or moving the CLI into `data.py`, which the spec's assumption "so that the loader does not grow a CLI" rejects).
  The choice also decides the wording of the `CLAUDE.md` "dependencies pointing down only" line (next finding).
- **MEDIUM** `CLAUDE.md:149-160` (Architecture module map): stale after this change. The pure core list lacks `stats`, the I/O list lacks `explore`, and "dependencies pointing down only" is false while the exception stands. **Needs rework:** add `stats` (pure: dataset summary and its Markdown) and `explore` (io: the `python -m movie_recommender.explore` entry point) to the map; once the decision above is made, describe the exception or the new layer.
- **MEDIUM** `src/movie_recommender/stats.py:65`: surviving mutant S10, `counts.get(r, 0)` → `counts.get(r, 1)` passes the suite, with and without real data. B10's "mapping rating 1…5 → count" is unproven for a rating that never occurs, because both the AC8 fixture and the real data contain all five values. **Needs rework:** add a `test_stats.py` case whose ratings lack one value (for example no 2s) and assert `rating_counts[2] == 0`.
- **MEDIUM** `src/movie_recommender/data.py:82,85`: surviving mutants D17 and D38. The plan's Risks require `build_dataset` to check dtype and range and raise, with tests asserting the exception and its message. D17 disables the `items["item_id"]` integer check (line 85); D38 narrows the loop over `_RATING_COLUMNS` to `["rating"]` (line 82), so a float `user_id`, `item_id` or `timestamp` goes unchecked (only `rating` is tested, `tests/test_data.py:186`). **Needs rework:** add tests with a float `items["item_id"]` and a float `ratings["user_id"]`, asserting `ValueError` naming the column; a parametrised test over the four rating columns is enough.
- **LOW** `src/movie_recommender/stats.py:54`, `tests/test_stats.py:47`, `intents/2-load-explore-data/plan.md:230` (Progress): false number claim (pass 6). All three say float `ceil(0.10 * 50)` "can give 6". Measured: `0.10*50 == 5.0` and `math.ceil(0.10*50) == 5`; `math.ceil(0.10*n) == -(-n // 10)` for every n in 1..200,000, so S05 is equivalent. **Needs rework:** drop the false claim in the code and test comments (for example "integer ceil, exact for any n") and correct the Progress sentence (below the marker, so the implementer may edit it). The integer ceil may stay.
- **LOW** `tests/test_stats.py:30,54`: names claim what they cannot prove. `test_top_decile_one_item_of_five_with_tie_broken_by_lower_index` and `test_top_decile_tie_picks_lower_item_idx` cannot see the tie-break, because `DataSummary` exposes only the share and tied items have equal counts (S07, S08 survive, both equivalent). **Needs rework:** rename the two tests and their comments to say the share is the same whichever tied item is taken; do not add a field to expose the chosen items (that would be scope).
- **LOW** `src/movie_recommender/explore.py:38`: surviving mutant E11, removing `newline="\n"` survives; on Windows that writes CRLF into `notes/data.md`, and all tests read in text mode. **Needs rework:** in `tests/test_explore.py::test_write_creates_file_with_markers`, also assert `b"\r\n" not in target.read_bytes()`.
- **LOW** `README.md`: the new command and `notes/data.md` are not mentioned (pass 7). **Needs rework:** add one line to the command block, for example `uv run python -m movie_recommender.explore --write notes/data.md   # data summary into notes/data.md`.
- **LOW, no action**: additions beyond the plan and spec, each judged inside the spec's reach: `DataSummary.top_decile_items` (`stats.py:36`, carries the decile size into B11's table); the extra `ValueError`s (integer dtype checks required by the plan's Risks, `summarize` on empty ratings, broken or duplicate markers in `splice_block`); `quoting=3` (`data.py:67`, defensive: the real `u.item` has 0 lines containing `"`, D10 equivalent); thousands separators (B11 rendering, pinned by AC9 and AC12); `--write` on a file with no markers appends the block (B12 is silent; tested).
- **LOW, no action**: `data.py:75` (D39): dropping the item id from the unparsable-date message survives; the spec only requires a `ValueError`, and the test checks the value.

### Surviving mutants (the coordinator re-ran the non-equivalent ones)
- Non-equivalent, rework should kill: S10 `stats.py:65` `get(r, 0)` → `get(r, 1)`; D17 `data.py:85` `if not pd.api.types.is_integer_dtype(items["item_id"]):` → `if False:`; D38 `data.py:82` `for column in _RATING_COLUMNS:` → `for column in ["rating"]:`; E11 `explore.py:38` `path.open("w", encoding="utf-8", newline="\n")` → `path.open("w", encoding="utf-8")`. Message only, no rework expected: D39 `data.py:75`.
- Equivalent, judged: D03 `data.py:44` drop `dtype="int64"`; D04 `data.py:44` `sep="\t"` → `sep="\s+"`; D05 `data.py:52` drop `encoding="latin-1"` in `load_genres`; D07, D08 `data.py:65` dtype dict entries; D10 `data.py:67` `quoting=3` → `0`; D11 `data.py:70` `errors="coerce"` → `"raise"`; S05 `stats.py:55` `math.ceil(0.10 * n_items)`; S07 `stats.py:56` `kind="quicksort"`; S08 `stats.py:56` ties to the higher index.
- Killed (56): D01, D02, D06, D09, D12–D16, D18–D37, D40, S01–S04, S06, S09, S11–S16, E01–E10, E12–E15, A01–A03. This includes the path-wiring mutants carried over from §1's `tests/test_data_paths.py` (D33–D36), so the carried-over assertions hold.

### Not checked
- Ruff was not re-run per mutant (a mutant counts as killed only if pytest fails).
- The kit tests were not part of the per-mutant runs; the kit is unchanged by this diff.
- S05's equivalence was checked for n_items 1..200,000 only.
- `explore --write` was not run on the committed `notes/data.md` (to stay read-only); the printed block was compared with the file's block byte for byte instead and is identical.
- No Linux or macOS run: line endings (E11) and the `latin-1` path were seen on Windows only.
- Integrity (checksums) of the real `data/ml-100k` files.
- Owner-facing runtime behaviour of `main()` (help text, a bad `--write` path, a missing data directory): what the live check covers.

### Live check
- owed: rule 1. `src/movie_recommender/explore.py` has a `main()` entry point (`python -m movie_recommender.explore`).
- steps (from the main checkout after the merge, or now in the worktree with `MOVIELENS_DIR=C:/Users/eric/src/movie-recommender/data/ml-100k`):
  1. `uv run python -m movie_recommender.explore`. You should see two Markdown tables: Users 943, Items 1,682, Ratings 100,000, Sparsity 93.70%, Items with no rating 0, "Share of ratings on the top 10% of items (169 items) | 42.9%"; and ratings 1–5 = 6,110 / 11,370 / 27,145 / 34,174 / 21,201 (6.1% / 11.4% / 27.1% / 34.2% / 21.2%).
  2. `uv run python -m movie_recommender.explore --write notes/data.md`, then `git status --short`. You should see no change to `notes/data.md`: the write is idempotent and the hand-written "Reading the numbers" paragraph survives.
  3. Copy `notes/data.md` to a scratch file, edit a word above the markers and type junk between them, then run `uv run python -m movie_recommender.explore --write <scratch file>`. Your edit above the markers is kept and the junk is replaced by the tables.
  4. `uv run python -m movie_recommender.explore --help` shows the usage with `--write`.

### Verified myself vs. taken on trust
Verified by the reviewer at `ce59d42`: `npm run verify` exit 0 (77 passed, 3 skipped, ruff clean); `npm run check:intent` PASS; with `MOVIELENS_DIR` at the real data 80 passed, 0 skipped (AC11, AC12); `explore` stdout byte-identical to the block in `notes/data.md`; an independent pure-Python count on the real files gave 943 / 1,682 / 100,000, sparsity 93.6953%, ratings 6110 / 11370 / 27145 / 34174 / 21201, top 169 items hold 42.871%, 0 unrated items; every number in the interpretation paragraph is in the block and reproduces; 74 mutants run with a harness that asserted each change and restored the file from a byte copy; nothing pushed, `main` untouched.

**Coordinator, re-run** (worktree at `ce59d42`, `git status --short` clean after):
- `npm run verify`: `77 passed, 3 skipped`, ruff clean: matches the reviewer and the implementer.
- `npm run check:intent`: PASS: matches.
- S10, D38, D17: each `77 passed, 3 skipped`, survive: match. E11 (removing `newline="\n"` from line 38): `77 passed, 3 skipped`, survives: matches.

Taken on trust: that the real MovieLens files are unmodified; the implementer's commit-by-commit history (the reviewer read the cumulative diff); that `metadata.yml`'s gate entries reflect what the owner said.

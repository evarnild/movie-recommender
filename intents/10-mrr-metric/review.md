<!-- generated-by: movie-recommender/review@0.3.0 -->
# §10 review — Add MRR (mean reciprocal rank) to the evaluation harness

verdict: attest
tier: attested
reviewed-commit: 7d1dc4b
round: 2
sampled: yes
run: auto
live-check: not-needed

Round 2 re-reviews the rework only: the README word is fixed, no code or tests changed, and every check is green. **A post-merge full diff read is due**: `npm run sdlc:scan -- --sample-due auto --exclude 10` printed "nth attested auto change = 3, every 3, sampled: yes", and the verdict is `attest`, so `sampled: yes` applies. KonMari is skipped (`konmari: skip`, the owner's standing choice).

**Tier.** Attested, unchanged: the path table (`src/movie_recommender/metrics.py`, `tests/**`, `notes/**`, `README.md`, `intents/**`); `review_tier:` is empty; no CRITICAL or HIGH finding.

## Passes

| # | Pass | Result |
| --- | --- | --- |
| 1 | Intent and plan match | pass |
| 2 | Type check | pass |
| 3 | Behaviour against the spec | pass (no code changed since round 1) |
| 4 | Tests prove the behaviour | pass (no code changed; round 1 stands: 41 of 42 mutants killed, 1 harmless survivor) |
| 5 | Conventions | pass |
| 6 | Numbers in prose | pass |
| 7 | Documentation | pass (the round-1 finding is resolved) |
| 8 | Guardrails and hygiene | pass |
| 9 | Repository-specific footguns | pass (the list is empty) |
| 10 | Architecture | pass (no code changed) |

**What changed since round 1** (`git log b0b831f..HEAD`, 3 commits): `ce87333` the round-1 `review.md` only; `956943f` `README.md` and `plan.md` `## Progress` only; `7d1dc4b` `metadata.yml` `auto_round: 1 → 2` only. `git diff b0b831f..HEAD -- src tests` is empty. The README word diff shows exactly `five` removed and `six` added, on line 23 (the `--rank` comment). The `plan.md` hunk starts below the Progress marker ("### Rework, review round 1, 2026-11-30"). The new Progress entry's "349 passed, 27 skipped" was measured.

## Type check

```
> movie-recommender@0.0.0 check:intent
> node scripts/check-intent.mjs

type-check: PASS (intent 10, feature)
  note:  10 file(s), 466 line(s) changed outside intents/.
exit: 0
```

## Findings

Round 2: no new findings, none needing rework. Round 1, with resolutions:
- **LOW** `README.md:23` "five ranking metrics": was "Needs rework"; **resolved** in `956943f` (only that word changed).
- **LOW** `notes/results.md:53` "each of the five metrics" sits above a six-metric table: **worth a look, the owner's.** It stays true of its five-item list, and spec B4/B5 kept it out of scope; rewording it would be a spec change.
- **LOW** `src/movie_recommender/metrics.py:45-48`, the surviving "guard order swap" mutant: **worth a look, the owner's.** It matters only when `relevant` is empty and `k < 1` at once, and the spec does not say which error wins.
- **LOW** `tests/test_mmr_real.py:101-115` does not pin the pre-change Recall, NDCG, Coverage, Diversity or Popularity values of the 12 sweep rows: **worth a look, the owner's.** The existing data test comparing the committed block with a fresh run still catches drift, and AC5's list of pinned values names only the baseline and rank rows.
- Nits, unchanged: two "I3" docstring labels in `evaluate`; block parsing repeated across the three `*_real.py` tests.

## Mutation results

Not re-run: `src/` and `tests/` are byte-identical to round 1's reviewed commit (`b0b831f`). Round 1's results stand: 42 source mutants, 41 killed; "guard order swap" survived and needs no rework.

## Not checked

Carried over from round 1: ZDF's page (https://algorithmen.zdf.de/metriken) was not re-read (no network access in this run; the B5 statements about it are checked only against the spec's recorded reading of a fetch agent's report); the statistical significance of the MRR differences across 69 users beyond the passage's own caution; the §8 branch. New in round 2: no mutation re-run (code unchanged); the regeneration was not repeated (`notes/results.md` is unchanged since round 1, where it reproduced byte for byte).

## Live check

Not needed, for the round-1 reasons: rule 1: no runtime path touched (`train.py`, `coldstart.py`, any `main()`/`__main__.py` untouched, `metrics.py` has no `main()`, `explore.py` untouched); rule 2: `.claude/settings.json` untouched; rule 3: no Not-checked item is runtime behaviour (round 1's real-data regeneration reproduced the committed blocks byte for byte and left the PNG unchanged).

## Verified myself vs. taken on trust

Verified by the reviewer (round 2): HEAD `7d1dc4b` in its own worktree, nothing checked out; `git log`, `git diff --stat`, `git diff -- src tests` (empty) and the README word diff for `b0b831f..HEAD`; `npm run verify` (no `MOVIELENS_DIR`): exit 0, kit tests fail 0, ruff clean, 349 passed, 27 skipped; `npm run check:intent`: PASS; with `MOVIELENS_DIR`: 376 passed; `npm run sdlc:scan -- --sample-due auto --exclude 10`: sampled: yes; `git status --short` empty at the end, no edits made.

Verified by the coordinator, re-run:
- **Coordinator, re-run:** `uv run pytest -q` in the worktree at 7d1dc4b, no `MOVIELENS_DIR`: 349 passed, 27 skipped (matches the reviewer).
- **Coordinator, re-run:** `npm run check:intent`: PASS (intent 10, feature).
- **Coordinator, re-run:** `git diff b0b831f..HEAD --stat -- src tests`: empty; the README word diff: `-five` / `+six` only; `npm run sdlc:scan -- --sample-due auto --exclude 10`: "nth attested auto change = 3, every 3, sampled: yes".
- No mutant was listed as expected to die in this round, so none was re-run (the round-1 survivor was re-run in round 1 and stays equivalent in effect).

Taken on trust: the ZDF page content as recorded in the spec; the owner's option-A decision (`k < 1` guard with its own message) as recorded in `plan.md` and `metadata.yml`.

# Round 1 (history)

## §10 review round 1 — Add MRR (mean reciprocal rank) to the evaluation harness

verdict: rework
tier: attested
reviewed-commit: b0b831f
round: 1
sampled: no
run: auto
live-check: not-needed

**Tier.** Attested, set by the path table: `src/movie_recommender/metrics.py` is not on the Reviewed list, and `tests/**`, `notes/results.md` and `intents/**` ask for Attested or less. `review_tier:` is empty; no CRITICAL or HIGH finding; no Not-checked item bears on what a user receives or on data handling.

**Sampling.** `npm run sdlc:scan -- --sample-due auto --exclude 10` printed "nth attested auto change = 3, every 3, sampled: yes". The policy only allows `sampled: yes` on an `attest` verdict, so it stays `no` this round; the round that attests sets it to `yes` and tells the owner a post-merge full read is due. KonMari is skipped (`konmari: skip`).

## Passes

| # | Pass | Result |
| --- | --- | --- |
| 1 | Intent and plan match | pass |
| 2 | Type check | pass |
| 3 | Behaviour against the spec | pass |
| 4 | Tests prove the behaviour | pass (42 mutants: 41 killed, 1 survivor needing no rework) |
| 5 | Conventions | pass |
| 6 | Numbers in prose | pass |
| 7 | Documentation | findings (1) |
| 8 | Guardrails and hygiene | pass |
| 9 | Repository-specific footguns | pass (the list is empty) |
| 10 | Architecture | pass |

**Pass 1.** `git diff main...HEAD -- src` changes only `metrics.py`: `mrr_at_k` (lines 42-53), the `Metrics.mrr` field after `ndcg` (84), the `mrr=` line in `evaluate` (140) with an I3 docstring line, and the three renderers (151-155, 169-176, 205-214). `recall_at_k` and `ndcg_at_k` are untouched (owner option A). Other files: tests; `notes/results.md` (the three blocks and the one `###` passage); `plan.md` (only `## Progress` appended); `metadata.yml` (only `status: in-review` and `auto_round`). `explore.py`, `README.md` and the PNG are untouched; the notes edits stay inside the three blocks plus the passage, so nothing overlaps §8's section.

**Pass 3.** B1/AC1: `mrr_at_k` returns `1 / (index + 1)` for the first hit in `recommended[:k]` and `0.0` otherwise; it raises "relevant must not be empty" and "k must be at least 1" for `k < 1` (the recorded owner decision, option A; `recall_at_k(..., 0)` returns 0.0 and `ndcg_at_k(..., 0)` raises `ZeroDivisionError`). Every AC1 case is its own test (ranks 1, 2, 3, no hit, k+1, exactly k, later second hit, short list with and without a hit, numpy input, both guards with `match=`). B2/AC2: the field sits after `ndcg`; a new four-user fixture; the §4 five values still asserted unchanged. B3/AC3: exact strings at `k = 10` and `MRR@5` right after `NDCG@5` in all three renderers; the recall-change column unchanged. AC4: the explore tests compare the printed cell with `first_hit_mrr`, a plain loop that calls neither `mrr_at_k` nor the renderer. AC5: the real-data tests pin the old cells (baseline and rank literals, 69, 116) and check MRR in [0, 1]. AC7: no new import. Every `Metrics(...)` in `tests/` and `src/` is built by keyword (directly or through the `_m` helper); no positional 6-argument call remains.

**Pass 6 (all recomputed).**
- Four-user fixture, in exact fractions: MRR = 11/24 (per-user 1, 1/3, 0, 1/2); recall 13/24; NDCG 0.449020; coverage 7/10; diversity 53/72; popularity 1/2; at `k = 2` MRR = 3/8. The smallest gap between MRR and the other five is 0.0093 (to NDCG), so the 0.005 margin holds. Max, last and sum give 1, 1/2 and 11/6, all different from the mean. The §4 fixture's MRR is 0.5, equal to recall, as the plan says.
- The passage against the regenerated blocks: MRR@10 0.2280 (BPR), 0.1721 (popularity), 0.1055 (MSE); NDCG@10 0.1187, 0.1117, 0.0584; Recall@10 0.0961 (popularity) and 0.0874 (BPR); 69 users. MRR orders BPR > popularity > MSE like NDCG; Recall differs only in the top two places; "BPR's lead is wider on MRR@10 than on NDCG@10" holds (0.0559 against 0.0070). The definition sentence covers the same formula, per user over the top 10, 0 when no relevant item (the ZDF page does not specify that case) and rating ≥ 4 against "eine tatsächliche Interaktion". No "proves", no claim about ZDF's data, the 69-user noise caveat is present. The mmr MRR range in the block is 0.2180–0.2325.
- Progress counts measured: 349 passed / 27 skipped (`npm run verify`, no data); 376 passed with `MOVIELENS_DIR`.

**Regeneration (B4)**, on a `git archive HEAD` copy, writing to a scratch file: `explore --baseline --write`, `--rank --write`, `--mmr --write ... --figure <temp>` reproduce the committed `notes/results.md` byte for byte; a second run is byte-identical; the PNG is identical to the committed one and absent from `git diff --stat`. With the MRR column removed from every table line, the committed file equals `main`'s line for line (every old cell, header and separator), apart from the added `###` passage.

## Type check

```
> movie-recommender@0.0.0 check:intent
> node scripts/check-intent.mjs

type-check: PASS (intent 10, feature)
  note:  9 file(s), 464 line(s) changed outside intents/.
exit: 0
```

## Findings

- **LOW** `README.md:23`: the `--rank` line still says "compare both with popularity on the five ranking metrics"; the rank table now has six (MRR@10 added). The spec's "Out of scope" allows README edits "beyond what a changed column forces", and this one is forced by the new column; the plan's "no change expected" missed it.
  **Needs rework:** change "five ranking metrics" to "six ranking metrics" on that line and touch nothing else. (§8 also edits `README.md`: whichever branch merges second gets a one-word rebase conflict at most.)
- **LOW** `notes/results.md:53`: "Who wins on each of the five metrics" now sits under a six-metric table. It stays true of the five-item list it introduces, and the new `###` MRR subsection follows it. Spec B4/B5 forbid any other notes change and the plan kept it deliberately. **Worth a look:** the owner may want it reworded ("each of the five metrics above, MRR below"), which would be a spec change.
- **LOW** `src/movie_recommender/metrics.py:45-48`: a guard-order swap (the `k` guard before the empty-relevant guard) survives. It differs only when `relevant` is empty and `k < 1` at the same time, and the spec does not say which error wins. **Worth a look;** no rework.
- **LOW** `tests/test_mmr_real.py:101-115`: the new committed-mmr-block test pins only the headers, MRR in [0, 1], 69 and 116; it does not pin the pre-change Recall/NDCG/Coverage/Diversity/Popularity literals of the 12 sweep rows as the rank and baseline tests do (changing one old mmr cell, 0.1361 to 0.1362, in a scratch copy passed the three fast tests). The existing data test `test_committed_block_equals_a_fresh_full_run...` would catch any drift between code and the committed block, and the reviewer's byte comparison shows every mmr old cell unchanged. AC5's literal list names only the baseline and rank rows, so this is within the spec. **Worth a look.**

Nits (no action): two docstring lines in `evaluate` are both labelled "I3" (one from §4's spec, one from §10's); the block-parsing code is repeated inline across the three `*_real.py` tests instead of reusing `table_cells`.

## Mutation results (pass 4)

Each mutant ran on a `git archive HEAD` copy with `UV_OFFLINE=1 uv run --frozen python -m pytest` (full suite, no `MOVIELENS_DIR`); the harness checked each pattern count == 1 and that the file changed, then restored by byte copy. 41 killed, 1 survived.

- **Killed, `mrr_at_k`:** the cut-off (`[:k]` → `[:k+1]`, `[:k-1]`, none); the reciprocal (`1/(index+2)`, a 0-based rank, returning 1.0 on any hit); aggregation within a list (sum of reciprocals, last hit instead of first); the no-hit value 0.0 → 0.01; the empty-relevant guard `if False`; the `k` guard `if False`, `k<1` → `k<0`, and its message replaced by the relevant message.
- **Killed, `evaluate`:** `mrr=` computed with `ndcg_at_k` or `recall_at_k`; wrong k (`k+1`, a fixed `10`); another user's relevant set; mean → max, last user only, sum; the ndcg and mrr fields swapped.
- **Killed, renderers (each of the three):** the literal `MRR@10` in the header (and the MRR header dropped from mmr); the separator one column short; `.3f`; the ndcg and mrr cells swapped; the MRR cell moved after Coverage; the MRR cell printing NDCG.
- **Survived:** the guard-order swap (`metrics.py:45-48`), see the finding above; no rework expected.
- **Real-data tests** (scratch copy of the notes, with `MOVIELENS_DIR`): killed: a changed rank old cell (MSE coverage), a changed baseline users-dropped count, an mmr MRR cell > 1. Not caught by the fast tests: a changed mmr old cell (finding above).
- **Mutants a rework is expected to kill:** none (the only rework item is documentation).

Verdict on pass 4: the tests prove the behaviour, not merely pass: every behavioural line of the diff has a test that fails when it is mutated, the guards are tested with `match=` on their own messages, and the wiring is checked against an MRR computed apart from `mrr_at_k`.

## Not checked

- ZDF's page (https://algorithmen.zdf.de/metriken) was not re-read (no network in this run): "the ZDF page does not specify that case", the quoted formula and "eine tatsächliche Interaktion" are checked only against the spec's recorded reading of the page, which was a fetch agent's, not a person's.
- The implementer's own 24-mutant run was not re-run as such; the reviewer ran 42 of its own, which cover all of them.
- Whether the 69-user MRR differences are statistically meaningful beyond the passage's own caveat.
- The §8 branch was not reviewed; only this branch's footprint in `notes/results.md` and `README.md` was confirmed not to reach §8's section.

## Live check

Not needed: the diff touches none of the rule-1 runtime paths (`train.py`, `coldstart.py`, any module with a `main()`: `metrics.py` has none and `explore.py` is untouched); it does not touch `.claude/settings.json` (rule 2); no Not-checked item is runtime behaviour that only a live run can show (rule 3): the three regeneration commands, run by the reviewer on the real data, reproduced the committed `notes/results.md` byte for byte and the PNG unchanged.

## Verified myself vs. taken on trust

Verified by the reviewer:
- HEAD `b0b831f` on `feat/10-mrr-metric` in its own worktree; the merge base equals `main`; no remote; `main..HEAD` holds only §10 commits.
- `npm run verify` (no `MOVIELENS_DIR`): exit 0, kit tests pass, ruff "All checks passed!", 349 passed, 27 skipped. `npm run check:intent`: PASS. With `MOVIELENS_DIR`: 376 passed.
- The regeneration and old-versus-new block comparison above; the hand recomputation of the fixture values in exact fractions; 42 source mutants and 4 notes mutants; `git status --short` empty at the end; the worktree was never mutated (all mutation and regeneration ran on `git archive` copies).

Verified by the coordinator, re-run:
- **Coordinator, re-run:** `uv run pytest -q` in the worktree at b0b831f, no `MOVIELENS_DIR`: 349 passed, 27 skipped (matches the reviewer).
- **Coordinator, re-run:** `npm run check:intent`: PASS (intent 10, feature).
- **Coordinator, re-run:** the surviving mutant (guard-order swap in `mrr_at_k`, in the worktree, restored by copy, `git status --short` clean afterwards): SURVIVED (349 passed, 27 skipped), as reported. I also read `README.md:23` and `metrics.py:40-53`: both as the reviewer describes.

Taken on trust: the ZDF page's content as recorded in the spec; the owner's option-A decision as recorded in `plan.md` and `metadata.yml`.

<!-- generated-by: movie-recommender/spec@0.3.0 -->
# §9 spec — Step 8: wrap-up, README and interview notes

Accepted intent: [intent.md](intent.md)

Written against `main` at `ae79546`. §7 (`blocked_by: 7`, which waits on §6, §5
and §4) is **not merged**, and §8 (optional) may or may not be merged when this
is built: this spec relies on what `notes/results.md` will hold after §7
(`baseline`, `mf`, `rank`, `mmr` blocks, and the `coldstart` block when §8 has
shipped) and on `notes/accuracy_vs_diversity.png`. If the final blocks differ
from the specs of §4–§8 as read here, this spec needs a revision before it is
built.

## Sources that apply

| Source | What it settles |
| --- | --- |
| `docs/tutor-brief.md` → Step 8 | "`uv run pytest` passes. `notes/README.md`: what was built, the results table, the chart, what surprised him, and what he would do next at a real broadcaster (session-based recommendations, editorial rules, A/B tests, fairness across content types). Interview notes: help Eric draft three talking points **in his own words and with his own numbers**, for example: the cost of diversity in recall points; why MSE didn't rank well; how he'd handle cold start. Save them in `notes/interview.md`. Don't invent numbers. Remind Eric to report 'Python week 3 done' with his headline numbers in his Study plan conversation." |
| `docs/tutor-brief.md` → Rules, point 7 | "Be honest about results. If a model doesn't beat the baseline, say so and use it as a lesson." |
| `notes/data.md`, `notes/split.md`, `notes/results.md` | The only places the numbers may come from: generated blocks between `<!-- …:begin -->` and `<!-- …:end -->` markers (explore, split, baseline, mf, rank, mmr, and coldstart when it exists). |
| `intents/9-…/intent.md` → Constraints | "Numbers come from `notes/results.md`; none invented. Docs only, no product code. The talking points need Eric's own words, so the owner reviews them before accepting." |
| `PROGRESS.md` | "Maintained by the coordinator at each merge": still describes step 0. |

## Behaviour

**The notes**

- **B1.** `notes/README.md` is created, in English, with these sections in this
  order: **What this is** (two or three sentences: a small recommender on
  MovieLens 100K, built to be explained end to end, not a production system);
  **What was built** (one line per step with the module and the command that
  reproduces it); **Results** (the results table); **The trade-off chart** (the
  PNG embedded and one sentence on how to read it); **What surprised me**;
  **What I would do next at a real broadcaster**; **How to reproduce** (the
  commands from the repository `README.md` in order, noting that `data/` is
  not committed and where to download it).
- **B2.** The **Results** section reproduces the headline rows as a table copied
  from the generated blocks: the popularity baseline, MF (MSE) and MF (BPR) on
  the five metrics at k = 10 (from the `rank` block), and a second small table
  of the λ sweep's recall and diversity at `λ = 1.0` and `λ = 0.5` (from the
  `mmr` block). It states that the evaluation uses the validation period only,
  quotes the number of scored users, and says the comparison is noisy. No cell
  is typed from memory: each is copied from a block.
- **B3.** **What surprised me** is written from the actual results (for example
  whether MF beat popularity, the very small number of users left to score after
  the time split and cold-user dropping, the popularity share of the baseline's
  lists), quoting numbers only from the blocks; it names which of these the owner
  should confirm or replace with their own reaction.
- **B4.** **What I would do next at a real broadcaster** lists, in prose and
  with no numbers: session-based recommendations, editorial rules and a
  diversity floor as an editorial decision, A/B tests with the metrics of §4
  next to engagement, and fairness across content types and languages; each with
  one sentence on why. When §8 has not shipped, cold start for new content is
  listed here too.
- **B5.** `notes/interview.md` is created with **three talking points**, in the
  first person, each 4 to 6 sentences:
  1. **The cost of diversity**: what re-ranking with MMR cost in recall points
     at each `λ` against the gain in diversity and coverage (from the `mmr`
     block), and the editorial-decision framing.
  2. **Why MSE did not rank well**: the MF (MSE) row against popularity and
     against MF (BPR), from the `rank` block, and the reason in plain words
     (rating error versus ranking), saying so plainly whichever way the numbers
     fell.
  3. **Cold start**: when the `coldstart` block exists, the text-embedding row
     against the random row and what the experiment can and cannot show (titles
     and genres only, hold-out inside the train period); when it does not exist,
     the point says plainly that cold start was **not measured** in this project
     and describes the approach (embedding item metadata and matching to what the
     user liked) **without any number**.
- **B6.** Each talking point is marked `DRAFT: edit in your own words` and
  followed by an empty **In my own words** block, and a **Numbers used** list
  that names each number and the block it comes from (file and marker name),
  so the owner can check them. The file starts with a short note saying the
  wording is a draft for the owner to rewrite and that no number may be added
  that is not in the blocks.
- **B7.** `notes/interview.md` ends with a reminder, as a checklist line, to
  report "Python week 3 done" with the headline numbers in the Study plan
  conversation; the headline numbers listed there are copied from the blocks.
- **B8.** The repository `README.md` links to `notes/README.md` and
  `notes/interview.md` in one line, and `PROGRESS.md` is rewritten to the final
  state in the format of `docs/tutor-brief.md` (current step, last session,
  results so far with the three headline numbers, open questions, next), each
  number copied from the blocks.

**The provenance check**

- **B9.** `tests/test_notes_numbers.py` reads `notes/README.md`,
  `notes/interview.md` and `PROGRESS.md` and checks that every **measured
  number** in them appears in the generated blocks of `notes/data.md`,
  `notes/split.md` and `notes/results.md` (the text between the begin and end
  markers). A measured number is a numeric token that has a decimal part, a
  `%` sign, or a thousands separator, or an integer of three or more digits that
  is not a year (1900–2099), a port or a step label; the tokens are compared
  after normalising thousands separators and a trailing `%` or `pp`. Derived
  numbers (for example a recall change in points) must appear in a block as
  such, so the notes cannot quote a figure only they computed. The test lists
  the offending tokens and the file and line.
- **B10.** The check has an allow-list inside the test for non-measurement
  tokens it cannot tell apart (for example the dataset's published size
  "100K", the licence year, `k = 10`, `λ` values 0.5 to 1.0); every allow-list
  entry has a comment saying why. The test also proves it works: a synthetic
  text with an invented number fails, and the same text with a number from a
  block passes.
- **B11.** The check is skipped for a block that does not exist (`coldstart`
  when §8 has not shipped), and then any cold-start number in the notes fails it
  (there is nothing to match).

## Interpretations

- **I1.** "Eric supplies or edits the wording": the implementer drafts the
  first version in the first person from the measured numbers, marked as a
  draft, with room for the owner's own words (B6). The owner rewrites after the
  merge by editing the file directly or in a small adjustment intent. The notes
  are merged as drafts; this is the intent's own "Whether the talking points are
  drafted for Eric to rewrite" answered yes.
- **I2.** "Using measured numbers only" is enforced mechanically (B9–B11), so
  that the review does not rely on reading.
- **I3.** `PROGRESS.md` is rewritten here, not appended: it is the project's
  status file and still describes step 0.
- **I4.** The notes are in English (the owner works in English; the brief says
  to answer in English unless the owner writes otherwise).
- **I5.** The "Python week 3 done" reminder is a checklist line in
  `notes/interview.md` and is repeated in the coordinator's report at the end of
  the run; it is not posted anywhere.
- **I6.** If §8 ships after §9, `notes/interview.md` and `notes/README.md` will
  hold the "not measured" wording for cold start and need a follow-up edit;
  the order of delivery is the owner's call (§9 is `blocked_by` §7 only).

## Acceptance criteria

- **AC1** (B1): `notes/README.md` exists with the seven sections in order.
  Test: `tests/test_notes_numbers.py` (checks the headings and their order).
- **AC2** (B2): the two results tables are present and each cell matches the
  corresponding block (via B9); the number of scored users and the words
  "validation" and "noisy" appear in that section. Test:
  `tests/test_notes_numbers.py`.
- **AC3** (B3, B4): the "What surprised me" section has at least two statements
  and every number in it passes B9; the "next" section has no digits other than
  list numbering. Test: `tests/test_notes_numbers.py`.
- **AC4** (B5, B6, B7): `notes/interview.md` has exactly three points, each with
  `DRAFT: edit in your own words`, an **In my own words** block and a **Numbers
  used** list, and the closing checklist line; each point is 4 to 6 sentences;
  every number passes B9; the cold-start point has no digit when the
  `coldstart` block does not exist. Test: `tests/test_notes_numbers.py`.
- **AC5** (B8): the repository `README.md` links both notes; `PROGRESS.md` has
  the five fields, and its numbers pass B9. Test:
  `tests/test_notes_numbers.py`.
- **AC6** (B9, B10, B11): the provenance function flags an invented number,
  accepts a number from a block, normalises `1,234` and `0.0961` / `9.61%`
  consistently, ignores years and allow-listed tokens, and skips a missing
  block. Test: `tests/test_notes_numbers.py`.
- **AC7** (outcome): `uv run pytest` and `npm run verify` are green on the
  branch (and on `main` after the merge, which `deliver` checks). Proof: the
  verify step.
- **AC8** (prose, not automatable): the interpretations in the notes agree with
  the blocks (who wins on each metric, the direction of the diversity trade-off).
  Proof: review pass 6, with the owner's read of the two notes.

## Non-functional

- **Boundaries:** documentation and one test; no product code is changed.
- **Data:** only aggregates already in `notes/` are quoted; no user-level data.
- **Model use:** none.
- **Autonomy:** the implementer writes `notes/README.md`, `notes/interview.md`,
  the one-line README links, the rewritten `PROGRESS.md` and the provenance
  test; it does not run the experiments again and does not change any block.

## Out of scope

- Re-running or re-tuning any experiment, adding charts, changing any module.
- Posting anything outside the repository (the study-plan report).
- Writing the owner's final wording (B6 leaves the space for it).
- A German version of the notes.

## Assumptions I made

- The intent's "Expect the size to exceed the adjustment cap, hence a feature"
  still holds: two new notes, a rewritten status file, a README line and a
  test.
- No live check is owed: no runtime path (`train.py`, `coldstart.py`,
  `explore.py`) is touched. The review tier is Attested (docs and a test).
- The owner reads both notes at the review stop; the sentence quality is the
  owner's to judge, the numbers are checked by B9.
- §7 must be merged before this is built (`blocked_by: 7`, already recorded);
  whether §8 is merged first is the owner's choice (I6).

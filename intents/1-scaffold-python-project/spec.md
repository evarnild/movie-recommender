<!-- generated-by: movie-recommender/spec@0.3.0 -->
# §1 spec — Finish the project scaffolding: verify, lint, architecture, layout

Accepted intent: [intent.md](intent.md)

Written against `main` at `49299ab`.

The spec decides **what** gets built. It points at existing sources rather
than repeating them, and records the decisions that have no other home.

## Sources that apply

| Source | What it settles |
| --- | --- |
| `CLAUDE.md` → Commands | "§1 extends `verify` with the product's build, lint and tests, whatever the stack is. Keep it **one** command." |
| `CLAUDE.md` → Architecture | "None yet. §1 writes this section: the modules, the boundary between pure, tested logic and I/O (model calls, channels, storage), and the conventions worth knowing before editing." plus the list of what else §1 does (narrow `CORE_CODE`, fill `docs/architecture.md`, narrow `BUDGETED`, name the live-check and Reviewed-tier paths, define `setup:worktree`). |
| `docs/architecture.md` | "§1 names the layers, says which import rules enforce them (a lint rule, or a test that proves each rule fires)". Principles 1 and 2 are placeholders. |
| `REVIEW-POLICY.md` → Prerequisites | "Until §1 adds the product's test suite, only the kit itself (`scripts/`) meets this, so any `src/` change before then is reviewed as Reviewed." |
| `REVIEW-POLICY.md` → Live checks | "§1 adds the product's entry points, UI and integration adapters; until then this rule names nothing". |
| `scripts/intent-check-lib.mjs` | `export const CORE_CODE = [/^src\//];` and the TEST_RE list. |
| `scripts/size-budget-lib.mjs` | `BUDGETED` / `BUDGET_EXCLUDE`, "§1 narrows BUDGETED to the stack's source files". |
| `docs/tutor-brief.md` → Project layout | Module names: `data.py`, `split.py`, `metrics.py`, `baseline.py`, `model.py`, `train.py`, `rerank.py`, `coldstart.py`, under `src/recsys/` (read as `src/movie_recommender/`, `PROGRESS.md` decision). |
| `intents/1-…/intent.md` → Constraints | No real MovieLens data committed; no new dependency without a plan line. |

## Behaviour

**Verify**

- **B1.** `npm run verify` is one command that runs, in order, the kit tests
  (`npm run test:kit`), the Python lint (`npm run lint:py`) and the Python
  tests (`npm run test:py`). It exits non-zero when any of them fails, and
  stops at the first failure.
- **B2.** `npm run lint:py` runs `uv run ruff check` on `src/` and `tests/`;
  `npm run test:py` runs `uv run pytest`. Both work from a fresh clone after
  `uv sync` and need no network once synced.
- **B3.** Ruff and pytest are configured in `pyproject.toml` (no separate
  config files): ruff selects `E`, `F`, `I`, `B`, `UP` with line length 100;
  pytest uses `testpaths = ["tests"]` and a `needs_data` marker.
- **B4.** A test marked `needs_data` is skipped, with the reason "MovieLens
  100K not found", when the data directory (B5) lacks `u.data`; it runs when
  the data is present. The unmarked suite never reads real data.

**Data location**

- **B5.** One function `data_dir()` in `src/movie_recommender/config.py`
  returns the MovieLens directory: the environment variable `MOVIELENS_DIR`
  if set and non-empty, else `<repo root>/data/ml-100k`, where the repo root
  is two levels above `src/movie_recommender/`. It does no I/O (no existence
  check).
- **B6.** `data.py` has no absolute path: its two loaders take their paths
  from `data_dir()` (their loading logic and signatures otherwise stay for §2).
  `grep -rn "c:/" src/` finds nothing.

**Layout and ignore rules**

- **B7.** `tests/` holds `conftest.py` (registers the skip logic of B4) and
  `notes/` is tracked through a `.gitkeep`. `.gitignore` additionally
  covers `.ruff_cache/`, `.pytest_cache/` and `checkpoints/` (model files,
  written by §5); `data/` stays ignored.

**Architecture rules, enforced**

- **B8.** `docs/architecture.md` principle 1 and 2 name this layering, from
  the bottom up:
  1. `config`: paths only; imports nothing from the project.
  2. **pure core**: `split`, `metrics`, `baseline`, `rerank`, `model`. They
     take arrays, tensors and dataframes and return the same. They never
     import the I/O libraries listed in B9, and never `data`, `train` or
     `coldstart`.
  3. **I/O and orchestration**: `data` (reads dataset files), `train`
     (checkpoints, seeds, loops), `coldstart` (downloads an embedding model).
     They may import the pure core and `config`.
  Dependencies point down only.
- **B9.** `tests/test_architecture.py` enforces B8 by reading each module's
  imports with `ast` (no execution). A pure-core module fails if it imports
  `os`, `pathlib`, `shutil`, `requests`, `urllib`, `sentence_transformers`,
  `huggingface_hub`, or `torch.save`/`torch.load` by attribute, or a module
  above its layer. The checker is a pure function over source text, and a
  test per rule feeds it a violating snippet and sees it fail.
- **B10.** `docs/architecture.md` principle 8 is unchanged in wording; its
  "Recorded exceptions" table stays "(none yet)".

**Kit configuration for the Python stack**

- **B11.** `CORE_CODE` in `scripts/intent-check-lib.mjs` becomes
  `[/^src\/movie_recommender\/(?!__init__\.py$).+\.py$/]`: every product
  module except the package's `__init__.py`. (Their mistakes all feed the
  numbers Eric quotes in the interview.) Tests stay excluded by `TEST_RE`
  as today. The kit's own tests for `isCoreCode` stay green, with a test
  added for the new pattern.
- **B12.** `BUDGETED` in `scripts/size-budget-lib.mjs` becomes
  `[/^src\/movie_recommender\/.+\.py$/]`; `BUDGET_EXCLUDE` is unchanged.
  `npm run size:baseline -- --write` is run and `scripts/size-baseline.json`
  committed (expected `{}`: no file is over the limit).
- **B13.** `package.json` defines `setup:worktree` as `uv sync`.
- **B14.** `REVIEW-POLICY.md`:
  - Prerequisites: the sentence about `src/` being reviewed as Reviewed
    until §1 is replaced by one stating that `src/` meets the prerequisites
    once `npm run verify` runs pytest.
  - Live checks rule 1 names the runtime paths: `src/movie_recommender/train.py`
    (trains on real data and writes checkpoints), `src/movie_recommender/coldstart.py`
    (downloads a model), and any `__main__.py` or module with a `main()` entry
    point.
  - Reviewed-tier "by meaning" list: replaces "until §1 names the paths" with
    the paths that load model files or reach the network:
    `src/movie_recommender/train.py` (loads checkpoints with `torch.load`) and
    `src/movie_recommender/coldstart.py` (network download).
  - A path-table row puts `src/movie_recommender/**`, `tests/**` and
    `pyproject.toml` in Attested (as `src/**` not listed below already does).
- **B15.** `CLAUDE.md`:
  - "Project overview" no longer says Eric types the code or that the
    implementer agents run only on request; it says the tutor brief is a
    source of requirements (the step list), not a working rule.
  - "Architecture" is written from B8: module map, pure/I-O boundary, where
    the data path is configured (B5) and the conventions (seeds are set in
    `train`, never in the pure core; no real data in tests).
  - The Commands block describes `verify` as kit tests + lint + pytest and
    lists `lint:py`, `test:py` and `setup:worktree`.
- **B16.** `docs/tutor-brief.md` gets a one-paragraph banner at the top:
  superseded as working rules (agents write the code); kept for the step
  list and checkpoints. `PROGRESS.md` states that it is now maintained by
  the coordinator at each merge (one line, "last session" and "next").

## Interpretations

- **I1.** The brief says "`uv init --package`, pin Python 3.12, add deps,
  create the layout, `.gitignore` with `data/`" (Step 0). `pyproject.toml`
  already has `requires-python = ">=3.12"` and the dependencies, `.gitignore`
  already has `data/`: read as done, and only the *missing* layout parts (B7)
  are added. A `.python-version` file is not added.
- **I2.** `intents/1-…/intent.md` says "mypy or pyright?" is open. Read as:
  no type checker in §1; the code is typed by convention and ruff's `UP`/`B`
  catch what they can. A type checker can come as its own intent. (Code
  comment: none; recorded here.)
- **I3.** "CORE_CODE narrowed to the modules whose mistakes cost most"
  (`CLAUDE.md`): read as every product module, since all of them feed the
  reported numbers. At the intent-check level this means a core change in a
  feature or fix without a test change routes (B11).
- **I4.** The Step 0 checkpoint (`import torch`) is an environment check, not
  repo behaviour; it is left as the owner's own verification and not turned
  into a test (importing torch costs seconds in every test run).

## Acceptance criteria

- **AC1** (B1, B2): with a failing pytest test planted, `npm run verify`
  exits non-zero after the kit tests ran; with a ruff violation planted it
  exits non-zero before pytest. Proof: manual check run by the reviewer and
  coordinator (plant, run, restore by copy), outputs pasted in `review.md`.
- **AC2** (B3, B4): `uv run pytest -q` passes with the data present and
  with `MOVIELENS_DIR` pointing at an empty folder; in the second case the
  `needs_data` test is reported as skipped. Test: `tests/test_config.py`
  and a `needs_data` test `tests/test_data_present.py` asserting
  `u.data` has 100,000 lines.
- **AC3** (B5): `data_dir()` returns `MOVIELENS_DIR` when set, the default
  when unset, and the default when empty. Test: `tests/test_config.py`
  (three cases with `monkeypatch`; the default case asserts the path ends
  with `data/ml-100k`).
- **AC4** (B6): no source file contains an absolute drive path. Test:
  `tests/test_architecture.py::test_no_absolute_paths` scanning `src/`.
- **AC5** (B8, B9): the import checker accepts a compliant snippet and
  rejects, one snippet each: a pure-core module importing `pathlib`; a pure
  module importing `data`; `config` importing a project module; `data`
  importing `train`. Test: `tests/test_architecture.py`. A final test runs the
  checker over the real `src/` tree and passes.
- **AC6** (B11): `isCoreCode`-driven check treats `src/movie_recommender/data.py`
  as core, `src/movie_recommender/__init__.py` and `tests/test_x.py` as not.
  Test: `scripts/intent-check-lib.test.mjs`.
- **AC7** (B12): `isBudgeted('src/movie_recommender/x.py')` is true,
  `isBudgeted('scripts/x.mjs')` and `isBudgeted('tests/test_x.py')` are false.
  Test: `scripts/size-budget-lib.test.mjs`. `npm run size:baseline` reports no
  drift.
- **AC8** (B13): `npm run setup:worktree` exits 0 in a fresh worktree.
  Manual check by the coordinator at the spawn step (the worktree is created
  with it).
- **AC9** (B14–B16): the three documents say what B14–B16 list. Proof:
  review pass 7 reads them against the spec; no automated test.
- **AC10** (B7): `git check-ignore data/ml-100k/u.data .ruff_cache x/checkpoints/m.pt`
  lists all three; `notes/.gitkeep` is tracked. Manual check in review.

## Non-functional

- **Boundaries:** `config.py` owns the data path (B5). The kit scripts own
  `CORE_CODE` and the size budget. The architecture test is the only code
  enforcing B8.
- **Data:** no MovieLens data enters the repo; the tests that need it skip
  when it is absent (B4). `MOVIELENS_DIR` is a path, not a secret.
- **Model use:** none.
- **Autonomy:** the implementer changes only the files listed here; it does
  not change a warning cap or add a lint suppression. The one new dependency
  is `ruff` (dev group), pinned by `uv.lock`; the plan states why (a single
  fast tool for lint and import sorting, no plugins).

## Out of scope

- Any recommender logic (§2–§9), including real loader behaviour: §2 owns it.
- A type checker, a formatter gate (`ruff format`), pre-commit hooks, CI.
- Creating the modules named in B8 before their intents: the architecture
  test applies to modules that exist.
- Defining an end-to-end suite or its command in `REVIEW-POLICY.md`.

## Assumptions I made

- ruff only (no mypy or pyright), lint rules `E,F,I,B,UP`, line length 100.
- The data directory is configured by `MOVIELENS_DIR`, defaulting to
  `data/ml-100k` under the repo root. In a spawned worktree `data/` is absent
  (it is gitignored), so `needs_data` tests skip there unless
  `MOVIELENS_DIR` points at the main checkout's data.
- Layering: `config` < pure core < I/O and orchestration, with the module
  assignments of B8. `rerank` and `model` are pure core; `train` is I/O.
- This change edits `REVIEW-POLICY.md` and `scripts/intent-check-lib.mjs`,
  both Reviewed-tier by path, so the review will `escalate` and the owner
  reads the diff.
- Live-check paths are named for code that does not exist yet; that is
  deliberate so later intents inherit them.

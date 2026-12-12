# Decisions

One line per decision: what was decided, and why.

## Phase 1
- **Repo started empty → bootstrapped from the project instructions.** Nothing to preserve.
- **Single root `pyproject.toml`** mapping `casefile` → `engine/casefile` and `casefile_api` → `api/casefile_api`. One `pip install -e .[dev]` covers engine + API.
- **Body room is known to the player and equals the murder room.** A classic detective premise; the puzzle is *who* and *with what*, not where.
- **Murder weapon = the weapon kept in the murder room; weapon rooms are pairwise distinct.** Gives the spec's "weapon location" clue a crisp deductive role without inventing new clue types.
- **Murder slot drawn from 1..6** (never the first or last slot) so every case has a "before" and an "after".
- **At least two suspects have a motive**, so the motive flag never gives the answer away alone.
- **Walks prefer staying put (p=0.4)** so timelines look like people at a party, not random teleporters.
- **Culprit's walk is constrained by BFS distance** to be in the murder room at the murder slot; innocents' walks avoid the murder room at that slot — valid by construction, no rejection sampling.
- **Surnames unique per case** so narrative text can refer to "Mr./Ms. <surname>" unambiguously.
- **Victim is not tracked per slot** — only the murder slot matters for the rules.
- **Python ≥ 3.11 supported; CI runs 3.11 and 3.12.**

## Phase 2
- **`holds(truth, suspects)` instead of `holds(truth)`.** Forensic clues describe the killer's public attributes, which live on the suspects, not the ground truth.
- **`Case` lives in `casefile/case.py`**, separate from `model.py`, to avoid a circular import with the clue union.
- **Culprit-filter clues encode as `Or(culprit == s ...)` over matching suspects** — attributes are public facts, so no extra Z3 variables needed.
- **Murder rule encoded as `(pos[s][t] == body) == (culprit == s)` for every s at `mslot`** — one constraint expresses both "culprit present" and "alone".
- **Sightings/together/absence are reliable (camera or staff witness); only suspects' own statements can be lies.**
- **Culprit's lies in the pool: a false location at the murder slot and a false "I was with X".** These are the classic detective-story lies and give the rater alibi-lie reasoning to detect.
- **`ClueSetChecker` checks uniqueness as UNSAT(clues ∧ answer ≠ truth) with indicator literals.** Equivalent to find-model + blocking clause when the truth satisfies the clues, and one incremental call instead of two.
- **Z3 `unknown` raises** rather than being treated as sat/unsat — a silent wrong answer would break the uniqueness guarantee.

## Phase 3
- **Forensic attribute clues only enter the pool if ≥ 2 motive suspects match them.** Otherwise a unique shoe size named the killer and minimized cases collapsed to 2 clues.
- **The murder weapon's own location is never a clue — the weapon is found by eliminating the others.** Keeps the weapon a (small) deduction instead of a lookup.
- **Time-of-death windows are 1–3 slots wide (never exact).** An exact time made the "alone in the room" rule do all the work.
- **Shoe sizes drawn from 39–44** so footprints are shared by several suspects.
- **Reveal weights favour weak clues (absence, together, statements) over sightings** → more interesting minimized cases.
- **Minimization = one greedy pass in a seeded random order.** Produces an irreducible set (every remaining clue is necessary), which is what the spec asks for; a minimum set would be NP-hard to guarantee.
- **Generator retries derived seeds (sha256 of seed:attempt) until the human solver finishes**, so every served case has a complete walkthrough. `case.seed` stores the effective seed, so it reproduces exactly.
- **Human solver uses bitmasks and is sound by construction** (every rule is a valid inference; splits only remove refuted hypotheses), hence its answer always equals the truth when it finishes.
- **Depth-2 splits only branch on culprit / weapon / murder-time hypotheses**, with cell hypotheses at depth 1 — keeps rating fast enough for the 10k benchmark.
- **"Lie reasoning" counts towards Hard only when it actually narrows the culprit set.**
- **Benchmark verifies every case with `count_solutions(limit=2)`, `is_unique` and `truth_is_solution`** — three independent Z3 runs.

## Phase 4
- **Narrative uses its own RNG (`"narrative:<seed>"`)** so prose can change without changing clues/answers.
- **Narrative never reads the ground truth**; the culprit's lie is phrased exactly like any other statement.
- **Suspect bios avoid pronouns** — names carry no declared gender.
- **One accusation per case** (second → 409); solution unlocks only after it (403 before).
- **Scoring:** base 500/750/1000 for easy/medium/hard, −15% of base per hint, half score for right culprit + wrong weapon, 0 otherwise.
- **Hints never include the final "solved" step** — hints guide, they don't hand over the answer. Hints after the accusation are free.
- **Case ids are random 12-hex strings; store is an LRU `OrderedDict` (default cap 256, `CASEFILE_STORE_CAPACITY`).**
- **The API can also serve the built web app (`CASEFILE_WEB_DIST`)** so Docker needs only one container.

## Phase 5
- **API also mounted under `/api`** (same router twice); the web app always calls `/api/...`, so dev (Vite proxy) and prod (single container) use the same URLs.
- **No client-side router** — four tabs in one screen keep state simple and survive reloads via localStorage.
- **Timeline grid has one layer per room**: pick a room on the map, then mark each suspect/slot "here / not here". Marking "here" auto-marks every other room "not here"; a cell with all-but-one room excluded shows the deduced room; all rooms excluded = conflict (red).
- **Map layout: deterministic Fruchterman–Reingold + an axis-aligned box separation pass** so room labels never overlap.
- **Progress keyed by case id** in `localStorage` under `casefile:v1:`; the select screen offers "Resume" only if the API still has that case (the store is in-memory).
- **Fonts are system stacks (Georgia / Courier-style mono)** — no external font downloads, works offline.
- **Logic lives in pure TS modules (grid.ts, board.ts, layout.ts, storage.ts, api.ts)** so it is unit-testable without a DOM.

## Phase 6
- **First names are unique per case too** (screenshots showed three "Horace"s). Fixed deterministically without consuming RNG; `GENERATOR_VERSION` bumped to 2 and the 10k benchmark re-run on the final generator so published numbers match shipped code.
- **Witness names lower-case mid-sentence** ("At 23:00, the maid…"), capitalised only when they open the line.
- **Single container**: multi-stage Dockerfile builds the web app with Node 22, then serves it from the FastAPI app (`CASEFILE_WEB_DIST`) on Python 3.12-slim as a non-root user with a healthcheck.
- **Docker build verified locally** with a throwaway Dockerfile variant that only adds the sandbox's TLS-intercepting CA certificate; the committed Dockerfile is the clean version.
- **README numbers are rendered from `bench/results.json`** (`docs/build_readme.py` + `docs/README.template.md`) so they cannot drift from the benchmark.
- **Screenshots use a fixed seed (1908, hard, eight suspects)** via `docs/take_screenshots.py` (Playwright) against the production build.
- **`httpx2` added to dev deps** — newer Starlette's TestClient emits a deprecation warning without it.
- **`npm audit` reports a moderate advisory in Vite 5's dev server (esbuild).** Dev-only, not shipped in the image; left as is because Vitest 2 pins Vite 5.
- **CI actions bumped to checkout@v5 / setup-python@v6 / setup-node@v5 and Node 22** — the v4/v5 actions and Node 20 triggered deprecation warnings (Node 20 is end-of-life).

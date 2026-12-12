# Progress

## Phase 1 — Setup + world generator
- [x] Folder layout (engine/, api/, web/, bench/, docs/)
- [x] SPEC.md, PROGRESS.md, DECISIONS.md
- [x] Makefile (install, test, lint, bench, dev), pyproject.toml, .gitignore
- [x] GitHub Actions workflow (lint + tests on push)
- [x] Domain model: Room, Map, Suspect, Weapon, TimeSlot, GroundTruth, Case
- [x] Seeded world generator (connected 6–10 room manor map, suspects, valid timelines, culprit alone with victim)
- [x] Tests: determinism, adjacency, culprit alone, connectivity — 1,000-seed property test

## Phase 2 — Clues + Z3 solver
- [x] Every clue type as a Pydantic model with `to_z3(ctx)` and `holds(truth, suspects)`
- [x] solver.py: `is_consistent`, `find_solution`, `is_unique`, `count_solutions` (+ `solutions`, `truth_is_solution`, `is_valid`, incremental `ClueSetChecker`)
- [x] Alibi lies: innocent statements hard, culprit's optional (implication on culprit var)
- [x] Clue pool generator (cluegen.py) incl. the culprit's lies
- [x] Tests: generated clues hold + satisfiable, tiny unique/ambiguous cases, truth ∈ solutions (1,000 seeds), contradictions → UNSAT

## Phase 3 — Case generator, minimizer, difficulty rater, benchmark
- [x] Reveal clues (weighted by type) until unique, then minimize
- [x] `generate_case(seed, difficulty_target)` with deterministic seed retries
- [x] human_solver.py: propagation + case splits, walkthrough steps, Easy/Medium/Hard
- [x] bench/run_benchmark.py (multiprocessing) → bench/results.json + bench/RESULTS.md
- [x] Full 10,000-case benchmark run committed (0 ambiguous, 0 unsolvable)
- [x] Tests for minimizer irreducibility and human-solver correctness
- [x] CLI: `casefile generate --seed N [--difficulty d] [--public]`, `casefile verify case.json`

## Phase 4 — Narrative + FastAPI
- [x] Template narrative (title, intro, bios, ≥4 phrasings per clue type)
- [x] API endpoints: /health, POST /cases, GET /cases/{id}, accuse, hint, solution
- [x] LRU in-memory store; no truth leaks before accusation (test)
- [x] TestClient tests for all endpoints + errors

## Phase 5 — Detective-mode web UI
- [x] Case select (difficulty or case number), case file (intro, victim, suspect dossiers)
- [x] SVG map from the adjacency graph (force layout + box separation); click a room → its clues + timeline layer
- [x] Timeline grid suspects × slots with here / not here / unknown marks, auto-exclusion, deduction + conflict highlighting
- [x] Evidence board: pin, drag, string links, notes
- [x] Detective mode highlights clues (and map rooms) mentioning the selected suspect
- [x] Accuse screen + step-by-step walkthrough replay + true timeline
- [x] Hint button with counter (score drops 15% per hint)
- [x] Progress saved per case in localStorage (all access wrapped in try/catch)
- [x] Vite dev proxy `/api` → API; `make dev` runs both
- [x] Vitest tests: grid logic, board, layout, storage, clue helpers, API client (28 tests)

## Phase 6 — Polish
- [x] Dockerfile (multi-stage, one container serves API + web) + docker-compose.yml — build verified, container healthy
- [x] README with benchmark numbers, Mermaid diagram, uniqueness + difficulty explanations (rendered from bench/results.json)
- [x] Playwright screenshots in docs/screenshots/ (case select, case file, map + timeline, evidence board, solution replay)
- [x] docs/RESUME.md
- [x] Lint + all tests pass locally on Python 3.11 and 3.13; Starlette TestClient warning fixed
- [x] Benchmark made resumable (`--cache`, `--max-seconds`)

## Status: ✅ Project complete (all six phases)

Headline: 10,000 generated cases, 0 ambiguous, 0 unsolvable, every one re-verified with Z3;
median generation 98 ms; 6.0 clues per case after minimization; 42% easy / 39% medium / 19% hard.

## Future ideas
- Daily case: one shared seed per day with a leaderboard.
- More clue types: phone records, "heard a scream at T", locked doors that change the map mid-evening.
- Victim movement and body-moved cases (murder room ≠ body room).
- Smarter minimization (try to reach a minimum, not just irreducible, clue set) and a "clue budget" per difficulty.
- Explain contradictions in split steps more concretely (which cell emptied and why).
- Undo/redo and keyboard shortcuts in the timeline grid; auto-fill the grid from hard clues on request.
- Persist cases in SQLite so the server can restart without losing games.
- Mobile layout for the evidence board (touch drag tuning).
- Export a case as a printable PDF dossier.

## Notes for next session
- Nothing unfinished. `make bench` takes ~22 min on 2 cores; use `--cache bench/.cache/rows.jsonl --max-seconds N` to run it in chunks.
- CI itself could not be observed from this sandbox; everything it runs (ruff, pytest on 3.11, tsc, Vitest, vite build) passes locally.

## Status: ✅ Project complete (all six phases)

Headline: 10,000 generated cases, 0 ambiguous, 0 unsolvable, every one re-verified with Z3;
median generation 98 ms; 6.0 clues per case after minimization; 42% easy / 39% medium / 19% hard.

## Future ideas
- Daily case: one shared seed per day with a leaderboard.
- More clue types: phone records, "heard a scream at T", locked doors that change the map mid-evening.
- Victim movement and body-moved cases (murder room ≠ body room).
- Smarter minimization (try to reach a minimum, not just irreducible, clue set) and a "clue budget" per difficulty.
- Explain contradictions in split steps more concretely (which cell emptied and why).
- Undo/redo and keyboard shortcuts in the timeline grid; auto-fill the grid from hard clues on request.
- Persist cases in SQLite so the server can restart without losing games.
- Mobile layout for the evidence board (touch drag tuning).
- Export a case as a printable PDF dossier.

## Notes for next session
- The 10k benchmark is being run against the Phase 3 code (narrative text does not change clue selection).
- Phases 1–2 complete. `Case` moved to `casefile/case.py` (it needs the clue union).
- The 1,000-seed Z3 property test takes ~100 s; acceptable, but a candidate for speed-up.

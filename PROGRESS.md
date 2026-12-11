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
- [ ] Full 10,000-case benchmark run committed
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
- [ ] Dockerfile + docker-compose.yml
- [ ] README with numbers, Mermaid diagram, uniqueness + difficulty explanations
- [ ] Playwright screenshots in docs/screenshots/
- [ ] docs/RESUME.md
- [ ] CI green, final PROGRESS update

## Notes for next session
- The 10k benchmark is being run against the Phase 3 code (narrative text does not change clue selection).
- Phases 1–2 complete. `Case` moved to `casefile/case.py` (it needs the clue union).
- The 1,000-seed Z3 property test takes ~100 s; acceptable, but a candidate for speed-up.

# Casefile

**Procedurally generated noir murder mysteries where every case is mathematically proven to have exactly one solution — then played in a detective-mode web UI.**

> **{{TOTAL}} generated cases · {{AMBIGUOUS}} ambiguous · {{UNSOLVABLE}} unsolvable — every one formally verified with the Z3 SMT solver.**
> Median generation time {{P50}} ms (p95 {{P95}} ms), {{AFTER}} clues per case on average after minimization (down from {{BEFORE}} revealed).

![Case file](docs/screenshots/case-file.png)

Rainmouth City. It always rains. Someone is dead in a grand old house, eight half-hour slots
between 20:00 and 23:30 are unaccounted for, and a handful of suspects all have a story. A
masked detective — the Nightjar — gets the file. So do you.

## Features

- **Proven-unique cases.** The generator encodes the whole case in Z3 and refuses to ship it
  unless the (culprit, weapon) answer is unique — checked with a blocking clause.
- **Minimal clue sets.** Clues are revealed until the case becomes unique, then every clue that
  isn't needed is removed. What's left is irreducible: drop any one clue and the case breaks.
- **Human-style difficulty rating.** A separate rule-based solver (no Z3) reasons like a person
  with a pencil — elimination, movement propagation, "suppose… contradiction" case splits and
  unmasking a liar — and grades each case Easy / Medium / Hard.
- **Step-by-step walkthroughs.** The rater's deductions become the hint system and the solution
  replay.
- **Lying killers.** Innocent suspects never lie; the culprit's alibi might. Z3 encodes each
  statement as `Implies(culprit != speaker, claim)`.
- **Deterministic.** Same seed → byte-identical case (map, people, clues, prose).
- **Template narrative.** Noir intros, suspect bios and 4+ phrasings per clue type (camera logs,
  witness statements, forensic reports, interrogation transcripts). No LLM.
- **Detective-mode UI.** SVG floor plan, a suspects × time logic grid, a cork evidence board with
  string, hints that cost points, and a replay of the proof.
- **10 clue types**, 6–10 rooms, 4–8 suspects, 3–5 weapons.

| | |
|---|---|
| ![Map and timeline](docs/screenshots/map-timeline.png) | ![Evidence board](docs/screenshots/evidence-board.png) |
| **Map & timeline grid** — click a room, mark who was (not) there | **Evidence board** — pin, annotate and string clues together |

![Solution replay](docs/screenshots/solution-replay.png)

## Architecture

```mermaid
flowchart LR
    S([seed]) --> W[World generator<br/>map · suspects · timelines]
    W --> P[Clue pool<br/>every true clue + the killer's lies]
    P --> R[Reveal clues<br/>weighted by type]
    R -->|is_unique?| Z{{Z3 SMT solver}}
    Z -->|not yet| R
    Z -->|unique| M[Minimize<br/>drop clues while still unique]
    M --> H[Human solver<br/>difficulty + walkthrough]
    H --> N[Narrative templates]
    N --> C[(Case)]
    C --> A[FastAPI<br/>in-memory LRU store]
    A -->|public case, hints,<br/>accuse, solution| UI[React + TS<br/>detective mode]
    C -.-> B[Benchmark<br/>10k seeds re-verified by Z3]
```

## How uniqueness is proven

Every case is translated into a set of constraints over integer variables:

| Variable | Meaning |
|---|---|
| `pos[s][t]` | room of suspect `s` at time slot `t` |
| `culprit`, `weapon`, `mslot` | the answer and the murder time |
| `wroom[w]` | room where weapon `w` was kept |

The **world rules** become constraints: people move only to adjacent rooms between slots; the
culprit has a motive; at `mslot` the set of suspects in the body room is exactly `{culprit}`
(`(pos[s][mslot] == body) == (culprit == s)` for every `s`); weapons are kept in distinct rooms
and the murder weapon is the one in the body room. Each **clue** adds one more constraint —
e.g. a sighting is `pos[X][T] == R`, an alibi is `Implies(culprit != X, pos[X][T] == R)`.

Then the proof is two solver calls:

1. `check()` → **SAT**. Read the model's answer `(c, w)`.
2. Add the **blocking clause** `Not(And(culprit == c, weapon == w))` and `check()` again →
   must be **UNSAT**.

UNSAT means no assignment of positions, times and weapon rooms — however strange — satisfies all
the clues with a different answer. Together with a third check that the ground truth itself
satisfies every constraint, that is a machine-checked proof that the case is fair and has exactly
one solution. The generator uses the same idea incrementally (clue indicator literals, so each
reveal/minimize step is a single `check` call), and the benchmark re-runs all three checks
independently on every case.

## How difficulty is rated

Z3 can solve any case instantly, so it says nothing about how hard a case feels. Casefile rates
cases with a second, deliberately human-like solver (`engine/casefile/human_solver.py`) that
keeps candidate sets of rooms per suspect per slot and applies only "pencil and grid" rules:

- direct elimination from clues; forensic filters on the suspect list;
- movement propagation forwards and backwards in time;
- the murder rule (alone in the body room) and weapon elimination;
- cleared suspects' statements become facts; an impossible statement unmasks the liar;
- **case splits**: assume something, propagate, and discard it on contradiction.

| Rating | What it takes |
|---|---|
| **Easy** | propagation alone |
| **Medium** | one level of "suppose X… contradiction" |
| **Hard** | nested (2-level) case splits, or catching the killer in a lie |

Every rule is sound, so the rater's answer always equals the ground truth (property-tested), and
its recorded steps double as hints and the post-accusation walkthrough.

Benchmark difficulty mix: {{EASY_PCT}} easy · {{MEDIUM_PCT}} medium · {{HARD_PCT}} hard
(see [bench/RESULTS.md](bench/RESULTS.md)).

## Quickstart

```bash
make install        # pip install -e ".[dev]"  +  npm ci in web/
make dev            # API on :8000, web on http://localhost:5173
```

or with Docker (one container serves the API and the built web app):

```bash
docker compose up --build    # → http://localhost:8000
```

Other commands:

```bash
make test                               # pytest + hypothesis, then Vitest
make lint                               # ruff + TypeScript
make bench                              # regenerate + re-verify 10,000 cases
casefile generate --seed 1908 --difficulty hard > case.json
casefile verify case.json               # {"solutions": 1, "unique": true, "truth_consistent": true}
```

API docs are served at `/docs` (OpenAPI). Endpoints: `GET /health`, `POST /cases`,
`GET /cases/{id}`, `POST /cases/{id}/hint`, `POST /cases/{id}/accuse`,
`GET /cases/{id}/solution` (only after an accusation — a test scans every earlier response to
make sure the answer never leaks).

## Project structure

```
engine/casefile/
  model.py         Room, Map, Suspect, Weapon, TimeSlot, GroundTruth
  case.py          Case aggregate
  world.py         seeded world generator (map, people, valid timelines)
  clues.py         10 clue types, each with to_z3() and holds()
  cluegen.py       pool of true clues (+ the culprit's lies)
  solver.py        Z3 encoding, is_unique / count_solutions / truth checks
  generator.py     reveal → minimize → rate → narrate
  human_solver.py  difficulty rater + walkthrough
  narrative.py     template prose
  cli.py           `casefile generate|verify`
api/casefile_api/  FastAPI app + LRU store
web/src/           React UI; pure-logic modules (grid, board, layout, storage, api) + components
bench/             run_benchmark.py, results.json, RESULTS.md
docs/              screenshots, screenshot script, RESUME.md
```

## Tech stack

Python 3.11+ · z3-solver · Pydantic v2 · FastAPI · pytest + Hypothesis · Ruff ·
React 18 + TypeScript + Vite (hand-written CSS) · Vitest · Playwright (screenshots) ·
Docker · GitHub Actions

## Docs

- [SPEC.md](SPEC.md) — full specification
- [DECISIONS.md](DECISIONS.md) — every design decision with a one-line reason
- [PROGRESS.md](PROGRESS.md) — build log by phase
- [bench/RESULTS.md](bench/RESULTS.md) — benchmark numbers

All names, places and characters are original.

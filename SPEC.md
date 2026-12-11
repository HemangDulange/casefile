# Casefile — Specification

Casefile is a procedural detective-case generator. Every generated case is **proven** to have
exactly one answer (culprit + weapon) using the Z3 SMT solver. A "detective mode" web UI lets a
player work the case like a logic puzzle.

## 1. Setting and tone

- Original noir setting: **Rainmouth City**, a rain-soaked port city watched over by a masked
  vigilante detective known only as **the Nightjar**.
- Each case takes place inside one grand old building of the city (a manor, club or hotel) whose
  rooms have manor-style names (Foyer, Library, Conservatory, Wine Cellar, ...).
- All names, characters and text are original. No Batman/DC (or any other franchise) names,
  characters, places or assets.

## 2. Domain model

| Entity     | Fields |
|------------|--------|
| `Room`     | `id` (0-based int), `name` |
| `Map`      | `rooms` (6–10), `edges` (undirected adjacency pairs). Always connected, no self loops, no duplicate edges. |
| `TimeSlot` | `index` 0–7, `label` "20:00" … "23:30" (30-minute slots) |
| `Suspect`  | `id`, `name`, `occupation`, `height_cm`, `shoe_size` (EU), `handedness` (left/right), `motive` (bool) + `motive_text` |
| `Weapon`   | `id`, `name` |
| `Victim`   | `name`, `occupation` |
| `GroundTruth` | `positions[suspect][slot]` (room id), `weapon_rooms[weapon]`, `culprit`, `weapon`, `murder_room`, `murder_slot` |
| `Case`     | seed, title, setting, map, slots, suspects (4–8), weapons (3–5), victim, `body_room`, clues, optional ground truth, difficulty, walkthrough, narrative |

### 2.1 World rules (always true, known to the player)

1. **Movement**: between consecutive slots a suspect either stays put or moves to an adjacent room.
2. **Motive**: the culprit has a motive (`motive = true`). At least two suspects have a motive.
3. **The murder**: the body is found in `body_room` (= `murder_room`). At the murder slot the
   culprit is in the murder room and is **alone with the victim** — no other suspect is there.
4. **Weapons**: each weapon is kept in its own room (weapon rooms are pairwise distinct). The
   murder weapon is the one kept in the murder room — the killer used what was at hand.
5. **Honesty**: innocent suspects never lie. Only the culprit's alibi statements may be false.
   Witnesses and cameras (non-suspects) are always reliable.

## 3. Clue types

| Kind | Meaning | Z3 encoding |
|------|---------|-------------|
| `sighting` | Camera or witness saw X in R at T | `pos[X][T] == R` |
| `together` | X and Y were in the same room at T | `pos[X][T] == pos[Y][T]` |
| `absence` | X was NOT in R at T | `pos[X][T] != R` |
| `weapon_location` | Weapon W was kept in room R | `wroom[W] == R` |
| `time_of_death` | Murder happened between slots A..B | `A <= mslot <= B` |
| `handedness` | Killer is left/right-handed | `Or(culprit == s for s with that hand)` |
| `shoe_size` | Footprint of size N at the scene | `Or(culprit == s for s with shoe N)` |
| `height` | Killer's height between H1..H2 cm | `Or(culprit == s for s in range)` |
| `alibi_location` | X claims "I was in R at T" | `Implies(culprit != X, pos[X][T] == R)` |
| `alibi_companion` | X claims "I was with Y at T" | `Implies(culprit != X, pos[X][T] == pos[Y][T])` |

Every clue model implements `to_z3(ctx)` (Z3 constraint) and `holds(ground_truth)` (plain Python
check). The culprit's alibi statements may be lies; an innocent's statement is effectively a hard
constraint (it is only optional if its speaker is the culprit).

## 4. Solver

- Z3 `Int` per suspect per slot (domain = room ids), plus `culprit`, `weapon`, `mslot`, and
  `wroom[w]` variables. World rules + clue constraints are asserted.
- `is_consistent(case)`: constraints are satisfiable.
- `find_solution(case)`: one model → (culprit, weapon, murder slot, positions).
- `is_unique(case)`: find a model, add the blocking clause
  `Not(And(culprit == c, weapon == w))`, require **UNSAT**.
- `count_solutions(case, limit)`: number of distinct (culprit, weapon) answers, up to `limit`.
- A case is **valid** iff (a) the ground truth satisfies every constraint and (b) the answer is
  unique.

## 5. Generator

1. Seeded RNG (`random.Random(seed)`): the same seed always gives the byte-identical case.
2. Build the world: map, suspects, weapons, victim, ground truth.
3. Build a pool of every true clue (plus the culprit's lies as alibi statements).
4. Reveal clues one at a time (weighted random by type) until the answer is unique.
5. **Minimize**: try dropping each revealed clue; keep the drop only if the case stays unique. The
   result is irreducible: removing any one remaining clue breaks uniqueness.
6. `generate_case(seed, difficulty_target)` deterministically retries derived seeds until the
   human-style rater gives the requested difficulty.

## 6. Difficulty rater (human solver)

A rule-based propagation solver (no Z3) in `human_solver.py` that mimics human deduction:
candidate room sets per suspect per slot, direct elimination from clues, adjacency propagation
(forward and backward), murder-rule reasoning, weapon reasoning, alibi-lie detection, and case
splitting (assume a hypothesis, propagate, refute on contradiction).

- **Easy**: propagation alone solves it.
- **Medium**: needs exactly one level of case split.
- **Hard**: needs nested (2+) case splits, or alibi-lie reasoning.

Every deduction step is recorded; the step list is stored on the case as the
**solution walkthrough** and feeds the hint system.

## 7. Narrative layer

Template-based, no LLM, deterministic by seed: case title, a noir intro paragraph set in Rainmouth
City, suspect bios, and every clue rendered as a natural sentence (witness statement, camera log,
forensic report, interrogation transcript), with at least 4 phrasing variants per clue type.

## 8. API (FastAPI)

| Method | Path | Notes |
|--------|------|-------|
| GET | `/health` | liveness |
| POST | `/cases` | body `{seed?, difficulty?}` → public case |
| GET | `/cases/{id}` | public case — never contains the ground truth |
| POST | `/cases/{id}/accuse` | `{culprit, weapon}` → correct/incorrect + score |
| POST | `/cases/{id}/hint` | next walkthrough step; each hint lowers the score |
| GET | `/cases/{id}/solution` | full walkthrough + truth, only after an accusation |

In-memory store with an LRU cap. OpenAPI docs at `/docs`.

## 9. Web UI ("detective mode")

Vite + React + TypeScript, hand-written CSS, dark rainy noir look (deep blues/charcoal, amber
highlights, monospace case files): case select, case file, SVG map, suspect × slot timeline grid,
evidence board with pinned cards and string lines, detective-mode highlighting, accusation +
walkthrough replay, hints with a counter, progress saved in localStorage.

## 10. Quality bar

- Tests for everything (pytest + hypothesis, Vitest). `make test` must pass before every push.
- Benchmark: 10,000 cases (seeds 0–9999) re-verified with Z3 — 0 ambiguous, 0 unsolvable.
- CI (GitHub Actions) runs lint + tests on push. No API keys, no paid services, no GPU.

## 11. Layout

```
engine/casefile/   Python package (model, world, clues, solver, generator, human_solver, narrative)
engine/tests/
api/casefile_api/  FastAPI app
api/tests/
web/               Vite + React + TS frontend
bench/             benchmark scripts + results
docs/              extra docs, screenshots
```

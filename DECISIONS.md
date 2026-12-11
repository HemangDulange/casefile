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

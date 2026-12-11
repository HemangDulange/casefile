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

# Casefile — resume material

Numbers come from [bench/RESULTS.md](../bench/RESULTS.md) (seeds 0–9999, generator version 2).

## Resume bullets

- **Built a procedural murder-mystery generator that proves every case has exactly one solution
  with the Z3 SMT solver** (blocking-clause uniqueness check); generated and independently
  re-verified **10,000 cases with 0 ambiguous and 0 unsolvable**, at a median of **98 ms** per
  case (p95 231 ms) in Python.
- **Designed a clue minimizer and a human-style difficulty rater**: incremental Z3 checks with
  indicator literals (~88 solver calls per case) cut clue sets from **40.8 to 6.0 clues on
  average** while keeping each one irreducible; a bitmask propagation solver with case splitting
  rates cases **42% easy / 39% medium / 19% hard** and produces step-by-step walkthroughs.
- **Shipped it as a full-stack app** — FastAPI (hints, scoring, LRU store, a test that proves no
  answer leaks before accusation) plus a React + TypeScript "detective mode" UI (SVG map,
  logic grid, evidence board), Dockerised in one multi-stage image with GitHub Actions CI and
  **112 automated tests** (pytest + Hypothesis property tests over 1,000 seeds, Vitest).

## LinkedIn description

Casefile generates noir murder mysteries in which every case is formally proven, with the Z3
SMT solver, to have exactly one culprit and weapon — 10,000 generated cases, 0 ambiguous. A
human-style solver rates each case's difficulty and powers hints and a step-by-step solution
replay in a React detective-mode web app.

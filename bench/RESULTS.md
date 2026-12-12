# Benchmark results

Seeds 0–9999, every case re-verified with Z3 (truth satisfies all constraints; blocking-clause check returns UNSAT).

| Metric | Value |
|---|---|
| Total cases generated | 10,000 |
| Ambiguous (more than one answer) | **0** |
| Unsolvable / inconsistent with ground truth | **0** |
| Avg clue pool size | 161.85 |
| Avg clues before minimization | 40.75 |
| Avg clues after minimization | 6.04 |
| Clues per case (min–max) | 3–17 |
| Difficulty: easy | 4,217 (42.2%) |
| Difficulty: medium | 3,856 (38.6%) |
| Difficulty: hard | 1,927 (19.3%) |
| Avg generation attempts per seed | 1.075 |
| Avg Z3 uniqueness checks per case | 87.7 |
| Generation time p50 | 98.0 ms |
| Generation time p95 | 231.4 ms |
| Re-verification time p50 | 145.1 ms |
| Wall time | 1314.8 s on 2 worker(s) |

Environment: Python 3.13.18, Linux x86_64, 2 CPU(s). Generator version 2.

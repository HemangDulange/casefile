"""Generate N cases (seeds 0..N-1), re-verify each with Z3, and write summary results.

python bench/run_benchmark.py                 # 10,000 cases, all cores
python bench/run_benchmark.py --n 200 --out /tmp/bench
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import statistics
import sys
import time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from casefile import GENERATOR_VERSION
from casefile.generator import generate_case_with_stats
from casefile.solver import count_solutions, is_unique, truth_is_solution

HERE = Path(__file__).resolve().parent


def run_one(seed: int) -> dict:
    case, stats = generate_case_with_stats(seed)
    t0 = time.perf_counter()
    n_solutions = count_solutions(case, limit=2)
    unique = is_unique(case)
    consistent = truth_is_solution(case)
    verify_s = time.perf_counter() - t0
    return {
        "seed": seed,
        "case_seed": case.seed,
        "attempts": stats.attempts,
        "rooms": len(case.map.rooms),
        "suspects": len(case.suspects),
        "weapons": len(case.weapons),
        "pool": stats.pool_size,
        "revealed": stats.revealed,
        "final": stats.final,
        "difficulty": case.difficulty,
        "walkthrough_steps": len(case.walkthrough),
        "z3_checks": stats.z3_checks,
        "gen_s": stats.seconds,
        "verify_s": verify_s,
        "solutions": n_solutions,
        "unique": unique,
        "truth_consistent": consistent,
    }


def percentile(values: list[float], p: float) -> float:
    ordered = sorted(values)
    k = max(0, min(len(ordered) - 1, round(p / 100 * (len(ordered) - 1))))
    return ordered[k]


def summarize(rows: list[dict], wall_s: float, workers: int) -> dict:
    gen = [r["gen_s"] for r in rows]
    ambiguous = sum(1 for r in rows if r["solutions"] > 1 or not r["unique"])
    unsolvable = sum(1 for r in rows if r["solutions"] == 0 or not r["truth_consistent"])
    diff = Counter(r["difficulty"] for r in rows)
    return {
        "generator_version": GENERATOR_VERSION,
        "total_generated": len(rows),
        "seeds": [rows[0]["seed"], rows[-1]["seed"]] if rows else [],
        "ambiguous": ambiguous,
        "unsolvable": unsolvable,
        "avg_clues_before_minimization": round(statistics.mean(r["revealed"] for r in rows), 2),
        "avg_clues_after_minimization": round(statistics.mean(r["final"] for r in rows), 2),
        "avg_clue_pool_size": round(statistics.mean(r["pool"] for r in rows), 2),
        "min_clues": min(r["final"] for r in rows),
        "max_clues": max(r["final"] for r in rows),
        "difficulty": {k: diff.get(k, 0) for k in ("easy", "medium", "hard")},
        "avg_attempts": round(statistics.mean(r["attempts"] for r in rows), 3),
        "avg_z3_checks": round(statistics.mean(r["z3_checks"] for r in rows), 1),
        "gen_time_p50_ms": round(percentile(gen, 50) * 1000, 1),
        "gen_time_p95_ms": round(percentile(gen, 95) * 1000, 1),
        "gen_time_max_ms": round(max(gen) * 1000, 1),
        "verify_time_p50_ms": round(percentile([r["verify_s"] for r in rows], 50) * 1000, 1),
        "wall_time_s": round(wall_s, 1),
        "workers": workers,
        "python": platform.python_version(),
        "machine": f"{platform.system()} {platform.machine()}, {os.cpu_count()} CPU(s)",
    }


def write_markdown(summary: dict, path: Path) -> None:
    d = summary["difficulty"]
    total = summary["total_generated"]

    def pct(x: int) -> str:
        return f"{100 * x / total:.1f}%" if total else "0%"

    lines = [
        "# Benchmark results",
        "",
        f"Seeds {summary['seeds'][0]}–{summary['seeds'][1]}, every case re-verified with Z3 "
        "(truth satisfies all constraints; blocking-clause check returns UNSAT).",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Total cases generated | {total:,} |",
        f"| Ambiguous (more than one answer) | **{summary['ambiguous']}** |",
        f"| Unsolvable / inconsistent with ground truth | **{summary['unsolvable']}** |",
        f"| Avg clue pool size | {summary['avg_clue_pool_size']} |",
        f"| Avg clues before minimization | {summary['avg_clues_before_minimization']} |",
        f"| Avg clues after minimization | {summary['avg_clues_after_minimization']} |",
        f"| Clues per case (min–max) | {summary['min_clues']}–{summary['max_clues']} |",
        f"| Difficulty: easy | {d['easy']:,} ({pct(d['easy'])}) |",
        f"| Difficulty: medium | {d['medium']:,} ({pct(d['medium'])}) |",
        f"| Difficulty: hard | {d['hard']:,} ({pct(d['hard'])}) |",
        f"| Avg generation attempts per seed | {summary['avg_attempts']} |",
        f"| Avg Z3 uniqueness checks per case | {summary['avg_z3_checks']} |",
        f"| Generation time p50 | {summary['gen_time_p50_ms']} ms |",
        f"| Generation time p95 | {summary['gen_time_p95_ms']} ms |",
        f"| Re-verification time p50 | {summary['verify_time_p50_ms']} ms |",
        f"| Wall time | {summary['wall_time_s']} s on {summary['workers']} worker(s) |",
        "",
        f"Environment: Python {summary['python']}, {summary['machine']}. "
        f"Generator version {summary['generator_version']}.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=10_000)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--out", type=Path, default=HERE)
    parser.add_argument(
        "--cache",
        type=Path,
        default=None,
        help="JSONL file of finished rows; an interrupted run resumes from it",
    )
    parser.add_argument(
        "--max-seconds", type=float, default=None, help="stop early (resume later via --cache)"
    )
    args = parser.parse_args(argv)

    seeds = list(range(args.start, args.start + args.n))
    done: dict[int, dict] = {}
    if args.cache and args.cache.exists():
        for line in args.cache.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                if row.get("generator_version") == GENERATOR_VERSION:
                    done[row["seed"]] = row
    todo = [s for s in seeds if s not in done]
    t0 = time.perf_counter()
    prior_wall = sum(r.get("_wall_share", 0.0) for r in done.values() if r["seed"] in seeds)
    cache_fh = None
    if args.cache:
        args.cache.parent.mkdir(parents=True, exist_ok=True)
        cache_fh = args.cache.open("a", encoding="utf-8")
    finished_all = True
    try:
        if args.workers <= 1:
            results = map(run_one, todo)
            pool = None
        else:
            pool = Pool(args.workers)
            results = pool.imap(run_one, todo, chunksize=8)
        last = time.perf_counter()
        for i, row in enumerate(results, 1):
            now = time.perf_counter()
            row["generator_version"] = GENERATOR_VERSION
            row["_wall_share"] = now - last
            last = now
            done[row["seed"]] = row
            if cache_fh:
                cache_fh.write(json.dumps(row) + "\n")
                cache_fh.flush()
            if i % 500 == 0:
                print(f"{len(done)}/{len(seeds)} cases", file=sys.stderr, flush=True)
            if args.max_seconds and now - t0 > args.max_seconds and i < len(todo):
                finished_all = False
                break
        if pool is not None:
            pool.terminate() if not finished_all else pool.close()
            pool.join()
    finally:
        if cache_fh:
            cache_fh.close()
    if not finished_all:
        print(f"stopped early: {len(done)}/{len(seeds)} cases cached", file=sys.stderr)
        return 2
    rows = [done[s] for s in seeds]
    wall = prior_wall + (time.perf_counter() - t0)

    summary = summarize(rows, wall, args.workers)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "results.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    write_markdown(summary, args.out / "RESULTS.md")
    print(json.dumps(summary, indent=2))
    return 0 if summary["ambiguous"] == 0 and summary["unsolvable"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

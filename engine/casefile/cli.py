"""Command line: `casefile generate --seed 42 --difficulty hard` / `casefile verify case.json`."""

from __future__ import annotations

import argparse
import json
import sys

from .case import Case
from .generator import generate_case
from .solver import count_solutions, truth_is_solution


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="casefile")
    sub = parser.add_subparsers(dest="cmd", required=True)
    gen = sub.add_parser("generate", help="generate a case as JSON")
    gen.add_argument("--seed", type=int, default=0)
    gen.add_argument("--difficulty", choices=["easy", "medium", "hard"])
    gen.add_argument("--public", action="store_true", help="omit the solution")
    ver = sub.add_parser("verify", help="re-verify a case JSON file with Z3")
    ver.add_argument("path")
    args = parser.parse_args(argv)

    if args.cmd == "generate":
        case = generate_case(args.seed, args.difficulty)
        if args.public:
            case = case.public_view()
        print(case.model_dump_json(indent=2))
        return 0

    with open(args.path, encoding="utf-8") as fh:
        case = Case.model_validate(json.load(fh))
    n = count_solutions(case, limit=2)
    report = {"solutions": n, "unique": n == 1}
    if case.truth is not None:
        report["truth_consistent"] = truth_is_solution(case)
    print(json.dumps(report))
    ok = n == 1 and report.get("truth_consistent", True)
    return 0 if ok else 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())

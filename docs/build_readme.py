"""Render README.md from docs/README.template.md and bench/results.json."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    r = json.loads((ROOT / "bench" / "results.json").read_text())
    total = r["total_generated"]
    d = r["difficulty"]

    def pct(n: int) -> str:
        return f"{100 * n / total:.0f}%"

    values = {
        "TOTAL": f"{total:,}",
        "AMBIGUOUS": str(r["ambiguous"]),
        "UNSOLVABLE": str(r["unsolvable"]),
        "P50": f"{r['gen_time_p50_ms']:.0f}",
        "P95": f"{r['gen_time_p95_ms']:.0f}",
        "AFTER": f"{r['avg_clues_after_minimization']:.1f}",
        "BEFORE": f"{r['avg_clues_before_minimization']:.1f}",
        "EASY_PCT": pct(d["easy"]),
        "MEDIUM_PCT": pct(d["medium"]),
        "HARD_PCT": pct(d["hard"]),
    }
    text = (ROOT / "docs" / "README.template.md").read_text()
    for key, val in values.items():
        text = text.replace("{{" + key + "}}", val)
    if "{{" in text.replace("{{Z3 SMT solver}}", ""):
        raise SystemExit("unfilled placeholder in README template")
    (ROOT / "README.md").write_text(text)


if __name__ == "__main__":
    main()

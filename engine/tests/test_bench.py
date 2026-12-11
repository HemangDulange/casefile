import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_benchmark_small_run(tmp_path):
    out = tmp_path / "bench"
    proc = subprocess.run(
        [
            sys.executable,
            str(ROOT / "bench" / "run_benchmark.py"),
            "--n",
            "6",
            "--workers",
            "2",
            "--out",
            str(out),
        ],
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert proc.returncode == 0, proc.stderr
    summary = json.loads((out / "results.json").read_text())
    assert summary["total_generated"] == 6
    assert summary["ambiguous"] == 0
    assert summary["unsolvable"] == 0
    assert sum(summary["difficulty"].values()) == 6
    assert "Ambiguous" in (out / "RESULTS.md").read_text()

"""Verify every published metric in docs/metrics.json appears verbatim in README.md."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS_PATH = ROOT / "docs" / "metrics.json"
README_PATH = ROOT / "README.md"

CHECK_SPECS: tuple[tuple[str, str], ...] = (
    ("tests_passed", "{val}"),
    ("line_coverage_pct", "{val:.2f}%"),
    ("num_entities", "{val}"),
    ("drifted_entities", "{val}"),
    ("two_way_masked", "{val}"),
    ("two_way_blame_acc_pct", "{val:.2f}%"),
    ("referee_blame_acc_pct", "{val:.2f}%"),
    ("alias_exposed_reqs", "{val:,}"),
    ("alias_served_reqs", "{val:,}"),
    ("alias_exposure_pct", "{val:.2f}%"),
    ("clean_alias_sec", "{val:.1f} s"),
    ("clean_gated_sec", "{val:.1f} s"),
    ("clean_overhead_pct", "{val:.2f}%"),
    ("global_far_pct", "{val:.2f}%"),
    ("stratified_far_pct", "{val:.2f}%"),
    ("stratified_recall_pct", "{val:.2f}%"),
    ("benign_global_psi", "{val:.4f}"),
    ("benign_stratified_psi", "{val:.4f}"),
    ("conservative_step1_blast", "{val}"),
    ("aggressive_step1_blast", "{val}"),
    ("conservative_clean_sec", "{val:.1f} s"),
    ("aggressive_clean_sec", "{val:.1f} s"),
    ("step1_blast_mult", "{val:.2f}x"),
)


def main() -> int:
    if not METRICS_PATH.is_file() or not README_PATH.is_file():
        print("ERROR: missing docs/metrics.json or README.md", file=sys.stderr)
        return 1

    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    readme = README_PATH.read_text(encoding="utf-8")

    missing = []
    for key, fmt in CHECK_SPECS:
        expected = fmt.format(val=metrics[key])
        if expected not in readme:
            missing.append(f"{key} (expected '{expected}')")

    if missing:
        print("NUMBERS CHECK FAILED:", file=sys.stderr)
        for item in missing:
            print(f"  - {item}", file=sys.stderr)
        return 1

    print(f"Numbers check passed ({len(CHECK_SPECS)} anchored receipts verified in README.md).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

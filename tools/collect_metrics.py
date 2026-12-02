"""Collect verified metrics from tests, coverage, 4 experiments, and git into docs/metrics.json."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REPORTS_DIR = ROOT / "reports"
RESULTS_DIR = ROOT / "experiments" / "results"
DOCS_DIR = ROOT / "docs"


def _git_sha() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True
        ).strip()
    except Exception:
        return "unknown"


def collect() -> dict[str, Any]:
    cov = json.loads((REPORTS_DIR / "coverage.json").read_text(encoding="utf-8"))
    e1 = json.loads((RESULTS_DIR / "exp1_three_way_parity.json").read_text(encoding="utf-8"))
    e2 = json.loads((RESULTS_DIR / "exp2_gke_rollout_exposure.json").read_text(encoding="utf-8"))
    e3 = json.loads(
        (RESULTS_DIR / "exp3_psi_mix_shift_false_alarms.json").read_text(encoding="utf-8")
    )
    e4 = json.loads((RESULTS_DIR / "exp4_rollout_surge_tradeoff.json").read_text(encoding="utf-8"))

    metrics = {
        "repo": "mlops-serving-parity",
        "commit": _git_sha(),
        "tests_passed": int(cov["tests_passed"]),
        "tests_failed": int(cov["failures"]) + int(cov["errors"]),
        "line_coverage_pct": float(cov["coverage_line_pct"]),
        "num_entities": int(e1["num_entities"]),
        "drifted_entities": int(e1["drifted_entities"]),
        "two_way_masked": int(e1["two_way_silent_masked_count"]),
        "two_way_blame_acc_pct": float(e1["two_way_blame_accuracy_pct"]),
        "referee_blame_acc_pct": float(e1["referee_blame_accuracy_pct"]),
        "alias_exposed_reqs": int(e2["corrupted_alias_unattested_requests"]),
        "alias_served_reqs": int(e2["corrupted_alias_served_requests"]),
        "alias_exposure_pct": float(e2["corrupted_alias_exposure_pct"]),
        "gated_exposed_reqs": int(e2["corrupted_gated_unattested_requests"]),
        "gated_blocked_pods": int(e2["corrupted_gated_blocked_pods"]),
        "clean_alias_sec": float(e2["clean_alias_rollout_sec"]),
        "clean_gated_sec": float(e2["clean_gated_rollout_sec"]),
        "clean_overhead_pct": float(e2["clean_attestation_overhead_pct"]),
        "global_far_pct": float(e3["global_false_alarm_rate_pct"]),
        "stratified_far_pct": float(e3["stratified_false_alarm_rate_pct"]),
        "stratified_recall_pct": float(e3["stratified_true_drift_recall_pct"]),
        "benign_global_psi": float(e3["mean_benign_global_psi"]),
        "benign_stratified_psi": float(e3["mean_benign_stratified_psi"]),
        "conservative_step1_blast": int(e4["conservative_step1_blast"]),
        "aggressive_step1_blast": int(e4["aggressive_step1_blast"]),
        "conservative_clean_sec": float(e4["conservative_clean_sec"]),
        "aggressive_clean_sec": float(e4["aggressive_clean_sec"]),
        "step1_blast_mult": float(e4["step1_blast_multiplier"]),
    }

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    out = DOCS_DIR / "metrics.json"
    out.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out} ({len(metrics)} metrics).")
    return metrics


if __name__ == "__main__":
    collect()

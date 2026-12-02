"""Experiment 3: Global PSI false alarms under benign mix shift vs covariate-stratified PSI."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mlops_serving_parity.config import load_policy
from mlops_serving_parity.drift import evaluate_mix_shift_vs_drift

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "experiments" / "results"


def run_experiment() -> dict[str, Any]:
    policy = load_policy(ROOT / "config" / "default_policy.json")
    comp = evaluate_mix_shift_vs_drift(policy.drift, seed=policy.seed)

    payload = {
        "experiment": "exp3_psi_mix_shift_false_alarms",
        "seed": policy.seed,
        "psi_threshold": policy.drift.psi_threshold,
        "benign_mix_windows": comp.benign_mix_windows,
        "true_drift_windows": comp.true_drift_windows,
        "global_false_alarm_rate_pct": comp.global_false_alarm_rate_pct,
        "stratified_false_alarm_rate_pct": comp.stratified_false_alarm_rate_pct,
        "global_true_drift_recall_pct": comp.global_true_drift_recall_pct,
        "stratified_true_drift_recall_pct": comp.stratified_true_drift_recall_pct,
        "mean_benign_global_psi": comp.mean_benign_global_psi,
        "mean_benign_stratified_psi": comp.mean_benign_stratified_psi,
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / "exp3_psi_mix_shift_false_alarms.json"
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_experiment(), indent=2))

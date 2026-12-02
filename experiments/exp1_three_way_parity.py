"""Experiment 1: Two-way symmetric feature parity vs three-way declarative referee."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mlops_serving_parity.config import load_policy
from mlops_serving_parity.parity import run_three_way_parity_audit

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "experiments" / "results"


def run_experiment() -> dict[str, Any]:
    policy = load_policy(ROOT / "config" / "default_policy.json")
    res = run_three_way_parity_audit(policy.parity, seed=policy.seed)

    payload = {
        "experiment": "exp1_three_way_parity",
        "seed": policy.seed,
        "num_entities": res.num_entities,
        "tolerance": res.tolerance,
        "verdict_counts": res.verdict_counts,
        "drifted_entities": res.drifted_entities,
        "two_way_detected_count": res.two_way_detected_count,
        "two_way_silent_masked_count": res.two_way_silent_masked_count,
        "two_way_blame_accuracy_pct": res.two_way_blame_accuracy_pct,
        "referee_blame_accuracy_pct": res.referee_blame_accuracy_pct,
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / "exp1_three_way_parity.json"
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_experiment(), indent=2))

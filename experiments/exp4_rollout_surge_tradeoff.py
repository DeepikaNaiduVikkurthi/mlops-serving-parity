"""Experiment 4: GKE maxSurge/maxUnavailable trade-off between deploy speed and step-1 blast."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mlops_serving_parity.attestation import compute_artifact_digest, simulate_gke_rollout
from mlops_serving_parity.config import load_policy

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "experiments" / "results"
SURGE_CONFIGS = ((1, 0), (1, 1), (2, 1), (2, 2), (4, 0), (4, 2))


def run_experiment() -> dict[str, Any]:
    base = load_policy(ROOT / "config" / "default_policy.json")
    expected_m = compute_artifact_digest(b"weights-v2.4.0-canonical", ("f1", "f2", "f3"))
    corrupted_m = compute_artifact_digest(b"weights-v2.4.0-stale", ("f1", "f2", "f3"))

    sweep: list[dict[str, Any]] = []
    for surge, unavail in SURGE_CONFIGS:
        pol = base.with_overrides(max_surge=surge, max_unavailable=unavail)
        clean_gated = simulate_gke_rollout(
            pol.rollout,
            expected_manifest=expected_m,
            loaded_manifest=expected_m,
            require_sha256_gate=True,
        )
        corrupt_alias = simulate_gke_rollout(
            pol.rollout,
            expected_manifest=expected_m,
            loaded_manifest=corrupted_m,
            require_sha256_gate=False,
        )
        step1_blast = corrupt_alias.steps[0].unattested_requests
        sweep.append(
            {
                "label": f"S{surge}/U{unavail}",
                "max_surge": surge,
                "max_unavailable": unavail,
                "clean_gated_sec": clean_gated.total_rollout_sec,
                "alias_step1_blast_requests": step1_blast,
                "alias_total_exposed_requests": corrupt_alias.unattested_requests,
                "alias_exposure_pct": corrupt_alias.unattested_exposure_pct,
            }
        )

    conservative = sweep[0]
    aggressive = sweep[-1]
    payload = {
        "experiment": "exp4_rollout_surge_tradeoff",
        "sweep": sweep,
        "conservative_step1_blast": conservative["alias_step1_blast_requests"],
        "aggressive_step1_blast": aggressive["alias_step1_blast_requests"],
        "conservative_clean_sec": conservative["clean_gated_sec"],
        "aggressive_clean_sec": aggressive["clean_gated_sec"],
        "step1_blast_multiplier": round(
            aggressive["alias_step1_blast_requests"] / conservative["alias_step1_blast_requests"],
            2,
        ),
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / "exp4_rollout_surge_tradeoff.json"
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_experiment(), indent=2))

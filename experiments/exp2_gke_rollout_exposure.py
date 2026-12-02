"""Experiment 2: GKE RollingUpdate silent exposure vs SHA-256 readiness probe overhead."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mlops_serving_parity.attestation import compute_artifact_digest, simulate_gke_rollout
from mlops_serving_parity.config import load_policy

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "experiments" / "results"


def run_experiment() -> dict[str, Any]:
    policy = load_policy(ROOT / "config" / "default_policy.json")
    expected_m = compute_artifact_digest(
        b"weights-v2.4.0-canonical", ("user_ctr_7d", "item_pop_30d", "price_zscore")
    )
    corrupted_m = compute_artifact_digest(
        b"weights-v2.4.0-stale-cache", ("user_ctr_7d", "item_pop_30d", "price_zscore")
    )

    corrupt_alias = simulate_gke_rollout(
        policy.rollout,
        expected_manifest=expected_m,
        loaded_manifest=corrupted_m,
        require_sha256_gate=False,
    )
    corrupt_gated = simulate_gke_rollout(
        policy.rollout,
        expected_manifest=expected_m,
        loaded_manifest=corrupted_m,
        require_sha256_gate=True,
    )
    clean_alias = simulate_gke_rollout(
        policy.rollout,
        expected_manifest=expected_m,
        loaded_manifest=expected_m,
        require_sha256_gate=False,
    )
    clean_gated = simulate_gke_rollout(
        policy.rollout,
        expected_manifest=expected_m,
        loaded_manifest=expected_m,
        require_sha256_gate=True,
    )

    overhead_pct = round(
        100.0
        * (clean_gated.total_rollout_sec - clean_alias.total_rollout_sec)
        / clean_alias.total_rollout_sec,
        2,
    )

    payload = {
        "experiment": "exp2_gke_rollout_exposure",
        "replicas": policy.rollout.replicas,
        "corrupted_alias_unattested_requests": corrupt_alias.unattested_requests,
        "corrupted_alias_served_requests": corrupt_alias.total_served_requests,
        "corrupted_alias_exposure_pct": corrupt_alias.unattested_exposure_pct,
        "corrupted_gated_unattested_requests": corrupt_gated.unattested_requests,
        "corrupted_gated_halted_step": corrupt_gated.rollout_halted_at_step,
        "corrupted_gated_blocked_pods": corrupt_gated.total_blocked_pods,
        "clean_alias_rollout_sec": clean_alias.total_rollout_sec,
        "clean_gated_rollout_sec": clean_gated.total_rollout_sec,
        "clean_attestation_overhead_pct": overhead_pct,
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / "exp2_gke_rollout_exposure.json"
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_experiment(), indent=2))

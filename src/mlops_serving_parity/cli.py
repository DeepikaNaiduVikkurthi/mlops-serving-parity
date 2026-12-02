"""Command-line interface for three-way parity, SHA-256 rollout attestation, and PSI drift.

Exit codes:
  0  Audit completed and requested gate passed.
  2  Requested --gate-mode failed (unattested exposure > 0 or unattributed drift).
  3  Policy validation error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from mlops_serving_parity.attestation import compute_artifact_digest, simulate_gke_rollout
from mlops_serving_parity.config import ParityPolicy, PolicyError, load_policy
from mlops_serving_parity.drift import evaluate_mix_shift_vs_drift
from mlops_serving_parity.parity import run_three_way_parity_audit
from mlops_serving_parity.storage import persist_audit_ledger

DEFAULT_POLICY_PATH = Path(__file__).resolve().parents[2] / "config" / "default_policy.json"


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mlops-serving-parity",
        description="Three-way feature parity, SHA-256 GKE rollout attestation, and PSI audit.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    audit_p = sub.add_parser("audit", help="Run full parity, rollout, and drift audit.")
    audit_p.add_argument("--policy", default=str(DEFAULT_POLICY_PATH))
    audit_p.add_argument("--compare", action="store_true")
    audit_p.add_argument("--json", action="store_true", dest="as_json")
    audit_p.add_argument("--sqlite-out", type=str, default=None)
    audit_p.add_argument(
        "--gate-mode",
        choices=("registry_alias_only", "sha256_readiness_gate"),
        default=None,
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint returning explicit exit codes."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        policy: ParityPolicy = load_policy(args.policy)
    except PolicyError as exc:
        print(f"Policy error: {exc}", file=sys.stderr)
        return 3

    parity_res = run_three_way_parity_audit(policy.parity, seed=policy.seed)
    expected_m = compute_artifact_digest(
        b"weights-v2.4.0-canonical", ("user_ctr_7d", "item_pop_30d", "price_zscore")
    )
    corrupted_m = compute_artifact_digest(
        b"weights-v2.4.0-stale-cache", ("user_ctr_7d", "item_pop_30d", "price_zscore")
    )
    sim_alias = simulate_gke_rollout(
        policy.rollout,
        expected_manifest=expected_m,
        loaded_manifest=corrupted_m,
        require_sha256_gate=False,
    )
    sim_gated = simulate_gke_rollout(
        policy.rollout,
        expected_manifest=expected_m,
        loaded_manifest=corrupted_m,
        require_sha256_gate=True,
    )
    drift_res = evaluate_mix_shift_vs_drift(policy.drift, seed=policy.seed)

    if args.sqlite_out:
        persist_audit_ledger(
            parity_res,
            [sim_alias, sim_gated],
            args.sqlite_out,
            run_id="cli-mlops-audit",
            seed=policy.seed,
        )

    if args.as_json:
        payload = {
            "parity": {
                "num_entities": parity_res.num_entities,
                "drifted_entities": parity_res.drifted_entities,
                "two_way_silent_masked_count": parity_res.two_way_silent_masked_count,
                "two_way_blame_accuracy_pct": parity_res.two_way_blame_accuracy_pct,
                "referee_blame_accuracy_pct": parity_res.referee_blame_accuracy_pct,
            },
            "rollout_corrupted": {
                "registry_alias_only_unattested_requests": sim_alias.unattested_requests,
                "registry_alias_only_exposure_pct": sim_alias.unattested_exposure_pct,
                "sha256_gate_unattested_requests": sim_gated.unattested_requests,
                "sha256_gate_blocked_pods": sim_gated.total_blocked_pods,
            },
            "drift": {
                "global_false_alarm_rate_pct": drift_res.global_false_alarm_rate_pct,
                "stratified_false_alarm_rate_pct": drift_res.stratified_false_alarm_rate_pct,
                "global_true_drift_recall_pct": drift_res.global_true_drift_recall_pct,
                "stratified_true_drift_recall_pct": drift_res.stratified_true_drift_recall_pct,
            },
        }
        print(json.dumps(payload, indent=2))
    else:
        print("MLOps Training-Serving Parity, SHA-256 Attestation & Stratified PSI Audit")
        print(
            f"1. 3-Way Parity ({parity_res.num_entities} entities): "
            f"2-way blame acc={parity_res.two_way_blame_accuracy_pct:.2f}% "
            f"(masked={parity_res.two_way_silent_masked_count}) | "
            f"3-way referee acc={parity_res.referee_blame_accuracy_pct:.2f}%"
        )
        print(
            f"2. Corrupted GKE Rollout ({policy.rollout.replicas} replicas): "
            f"alias-only exposed {sim_alias.unattested_requests}/{sim_alias.total_served_requests} "
            f"reqs ({sim_alias.unattested_exposure_pct:.2f}%) | "
            f"SHA-256 gate exposed {sim_gated.unattested_requests} reqs "
            f"(halted step {sim_gated.rollout_halted_at_step})"
        )
        print(
            f"3. PSI Mix-Shift Benchmark: global FAR={drift_res.global_false_alarm_rate_pct:.2f}% "
            f"vs stratified FAR={drift_res.stratified_false_alarm_rate_pct:.2f}% "
            f"(true-drift recall={drift_res.stratified_true_drift_recall_pct:.2f}%)"
        )

    if args.gate_mode == "registry_alias_only" and sim_alias.unattested_requests > 0:
        return 2
    if args.gate_mode == "sha256_readiness_gate" and sim_gated.unattested_requests > 0:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

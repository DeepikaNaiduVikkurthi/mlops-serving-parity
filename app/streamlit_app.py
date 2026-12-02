"""Optional Streamlit dashboard for interactive MLOps parity and GKE rollout audits."""

from __future__ import annotations

from mlops_serving_parity.attestation import compute_artifact_digest, simulate_gke_rollout
from mlops_serving_parity.config import ParityPolicy
from mlops_serving_parity.drift import evaluate_mix_shift_vs_drift
from mlops_serving_parity.parity import run_three_way_parity_audit


def run_app() -> None:
    """Launch Streamlit UI when optional [app] extra is installed."""
    import streamlit as st  # type: ignore[import-not-found]

    st.set_page_config(page_title="MLOps Serving Parity Auditor", layout="wide")
    st.title("MLOps Serving Parity & SHA-256 GKE Attestation")

    max_surge = st.sidebar.slider("GKE maxSurge", 1, 4, 1)
    policy = ParityPolicy().with_overrides(max_surge=max_surge)
    parity_res = run_three_way_parity_audit(policy.parity, seed=policy.seed)
    drift_res = evaluate_mix_shift_vs_drift(policy.drift, seed=policy.seed)

    exp_m = compute_artifact_digest(b"weights-v2.4.0-canonical", ("f1", "f2", "f3"))
    bad_m = compute_artifact_digest(b"weights-v2.4.0-stale", ("f1", "f2", "f3"))
    sim_alias = simulate_gke_rollout(
        policy.rollout, expected_manifest=exp_m, loaded_manifest=bad_m, require_sha256_gate=False
    )

    c1, c2, c3 = st.columns(3)
    c1.metric("3-Way Referee Accuracy", f"{parity_res.referee_blame_accuracy_pct:.2f}%")
    c2.metric("Alias-Only Exposed Reqs", f"{sim_alias.unattested_requests}")
    c3.metric("Stratified PSI False Alarms", f"{drift_res.stratified_false_alarm_rate_pct:.2f}%")


if __name__ == "__main__":
    run_app()

"""In-process SHA-256 weight + schema attestation and deterministic GKE RollingUpdate simulator.

Proves why an MLflow/Vertex AI registry alias (`production -> v2`) cannot prevent a
silent exposure window when a serving container loads a mismatched weight or schema
artifact, and quantifies both the exposure eliminated and the clean-rollout latency
overhead introduced by cryptographic readiness probes.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass

from mlops_serving_parity.config import RolloutConfig


@dataclass(frozen=True)
class ArtifactManifest:
    """Cryptographically signed model weight and preprocessing schema manifest."""

    model_name: str
    version: str
    weight_sha256: str
    schema_sha256: str


@dataclass(frozen=True)
class RolloutStep:
    """Single GKE RollingUpdate step telemetry."""

    step_idx: int
    healthy_old_pods: int
    ready_new_pods: int
    unattested_new_pods: int
    blocked_pods: int
    served_requests: int
    unattested_requests: int


@dataclass(frozen=True)
class RolloutSimulation:
    """Outcome of a GKE RollingUpdate under alias-only vs SHA-256 readiness gating."""

    policy_mode: str
    artifact_corrupted: bool
    rollout_completed: bool
    rollout_halted_at_step: int | None
    total_steps: int
    total_rollout_sec: float
    total_served_requests: int
    unattested_requests: int
    unattested_exposure_pct: float
    total_blocked_pods: int
    steps: tuple[RolloutStep, ...]


def compute_artifact_digest(
    weights_payload: bytes,
    schema_fields: tuple[str, ...],
    *,
    model_name: str = "recsys-ranker",
    version: str = "v2.4.0",
) -> ArtifactManifest:
    """Compute canonical SHA-256 digests for model weights and ordered feature schema."""
    w_hash = hashlib.sha256(weights_payload).hexdigest()
    schema_bytes = json.dumps(list(schema_fields), separators=(",", ":")).encode("utf-8")
    s_hash = hashlib.sha256(schema_bytes).hexdigest()
    return ArtifactManifest(
        model_name=model_name,
        version=version,
        weight_sha256=w_hash,
        schema_sha256=s_hash,
    )


def verify_pod_attestation(expected: ArtifactManifest, loaded: ArtifactManifest) -> bool:
    """Return True iff both weight SHA-256 and preprocessing schema SHA-256 match."""
    return (
        expected.weight_sha256 == loaded.weight_sha256
        and expected.schema_sha256 == loaded.schema_sha256
    )


def simulate_gke_rollout(
    config: RolloutConfig,
    *,
    expected_manifest: ArtifactManifest,
    loaded_manifest: ArtifactManifest,
    require_sha256_gate: bool,
) -> RolloutSimulation:
    """Simulate a deterministic GKE RollingUpdate with or without SHA-256 readiness probing."""
    policy_mode = "sha256_readiness_gate" if require_sha256_gate else "registry_alias_only"
    corrupted = not verify_pod_attestation(expected_manifest, loaded_manifest)
    batch_size = max(1, config.max_surge + config.max_unavailable)
    num_steps = math.ceil(config.replicas / batch_size)

    old_pods = config.replicas
    new_pods = 0
    steps: list[RolloutStep] = []
    halted_step: int | None = None
    total_blocked = 0

    for step in range(1, num_steps + 1):
        to_replace = min(batch_size, old_pods)
        if require_sha256_gate and corrupted:
            # Cryptographic readiness probe rejects corrupted pods before routing traffic!
            total_blocked += to_replace
            halted_step = step
            steps.append(
                RolloutStep(
                    step_idx=step,
                    healthy_old_pods=old_pods,
                    ready_new_pods=0,
                    unattested_new_pods=0,
                    blocked_pods=to_replace,
                    served_requests=config.requests_per_step,
                    unattested_requests=0,
                )
            )
            break

        old_pods -= to_replace
        new_pods += to_replace
        unattested_pods = new_pods if corrupted else 0
        total_ready = old_pods + new_pods
        bad_reqs = (
            int(round(config.requests_per_step * (unattested_pods / total_ready)))
            if total_ready > 0
            else 0
        )
        steps.append(
            RolloutStep(
                step_idx=step,
                healthy_old_pods=old_pods,
                ready_new_pods=new_pods,
                unattested_new_pods=unattested_pods,
                blocked_pods=0,
                served_requests=config.requests_per_step,
                unattested_requests=bad_reqs,
            )
        )

    total_reqs = sum(s.served_requests for s in steps)
    bad_total = sum(s.unattested_requests for s in steps)
    exposure_pct = round(100.0 * bad_total / total_reqs, 2) if total_reqs else 0.0
    step_sec = config.base_step_sec + (
        config.attestation_overhead_sec if require_sha256_gate else 0.0
    )
    total_sec = round(len(steps) * step_sec, 2)

    return RolloutSimulation(
        policy_mode=policy_mode,
        artifact_corrupted=corrupted,
        rollout_completed=(halted_step is None),
        rollout_halted_at_step=halted_step,
        total_steps=len(steps),
        total_rollout_sec=total_sec,
        total_served_requests=total_reqs,
        unattested_requests=bad_total,
        unattested_exposure_pct=exposure_pct,
        total_blocked_pods=total_blocked,
        steps=tuple(steps),
    )

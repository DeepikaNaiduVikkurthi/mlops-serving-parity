"""Configuration schema, JSON loader, and invariant validation for MLOps serving parity."""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any


class PolicyError(ValueError):
    """Raised when an MLOps parity or rollout policy violates an invariant."""


@dataclass(frozen=True)
class ParityConfig:
    """Three-way feature parity check sizing and numeric tolerance."""

    num_entities: int = 300
    tolerance: float = 0.001


@dataclass(frozen=True)
class RolloutConfig:
    """GKE RollingUpdate geometry and attestation probe overhead."""

    replicas: int = 8
    max_surge: int = 1
    max_unavailable: int = 1
    requests_per_step: int = 500
    attestation_overhead_sec: float = 4.0
    base_step_sec: float = 30.0


@dataclass(frozen=True)
class DriftConfig:
    """Population Stability Index (PSI) binning and alert threshold."""

    psi_threshold: float = 0.20
    num_bins: int = 10


@dataclass(frozen=True)
class ParityPolicy:
    """Complete validated configuration for parity, attestation, and drift audits."""

    seed: int = 42
    parity: ParityConfig = ParityConfig()
    rollout: RolloutConfig = RolloutConfig()
    drift: DriftConfig = DriftConfig()

    def validate(self) -> None:
        """Verify all parity, rollout, and drift parameters."""
        if self.seed < 0:
            raise PolicyError("seed must be non-negative")
        p = self.parity
        if p.num_entities < 20 or p.num_entities > 100_000:
            raise PolicyError("num_entities must be in [20, 100000]")
        if p.tolerance <= 0.0 or p.tolerance > 1.0:
            raise PolicyError("tolerance must be in (0.0, 1.0]")

        r = self.rollout
        if r.replicas < 2 or r.replicas > 512:
            raise PolicyError("replicas must be in [2, 512]")
        if r.max_surge < 0 or r.max_surge > r.replicas:
            raise PolicyError("max_surge must be in [0, replicas]")
        if r.max_unavailable < 0 or r.max_unavailable >= r.replicas:
            raise PolicyError("max_unavailable must be in [0, replicas - 1]")
        if r.max_surge == 0 and r.max_unavailable == 0:
            raise PolicyError("max_surge and max_unavailable cannot both be 0")
        if r.requests_per_step < 10:
            raise PolicyError("requests_per_step must be >= 10")
        if r.attestation_overhead_sec < 0.0 or r.base_step_sec <= 0.0:
            raise PolicyError("step timings must be non-negative and base_step_sec > 0")

        d = self.drift
        if d.psi_threshold <= 0.0 or d.psi_threshold > 5.0:
            raise PolicyError("psi_threshold must be in (0.0, 5.0]")
        if d.num_bins < 4 or d.num_bins > 50:
            raise PolicyError("num_bins must be in [4, 50]")

    def with_overrides(
        self,
        *,
        seed: int | None = None,
        max_surge: int | None = None,
        max_unavailable: int | None = None,
        tolerance: float | None = None,
    ) -> ParityPolicy:
        """Return a validated copy with selected parameters replaced."""
        new_p = replace(
            self.parity,
            tolerance=tolerance if tolerance is not None else self.parity.tolerance,
        )
        new_r = replace(
            self.rollout,
            max_surge=max_surge if max_surge is not None else self.rollout.max_surge,
            max_unavailable=(
                max_unavailable if max_unavailable is not None else self.rollout.max_unavailable
            ),
        )
        updated = replace(
            self,
            seed=seed if seed is not None else self.seed,
            parity=new_p,
            rollout=new_r,
        )
        updated.validate()
        return updated


def _require_dict(raw: dict[str, Any], key: str) -> dict[str, Any]:
    val = raw.get(key, {})
    if not isinstance(val, dict):
        raise PolicyError(f"policy section '{key}' must be a JSON object")
    return val


def load_policy(path: str | Path) -> ParityPolicy:
    """Load and validate a ParityPolicy from JSON."""
    p = Path(path)
    if not p.is_file():
        raise PolicyError(f"policy file not found: {p}")
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PolicyError(f"invalid JSON in policy file: {exc}") from exc
    if not isinstance(raw, dict):
        raise PolicyError("policy root must be a JSON object")

    try:
        p_raw = _require_dict(raw, "parity")
        r_raw = _require_dict(raw, "rollout")
        d_raw = _require_dict(raw, "drift")
        policy = ParityPolicy(
            seed=int(raw.get("seed", 42)),
            parity=ParityConfig(
                num_entities=int(p_raw.get("num_entities", 300)),
                tolerance=float(p_raw.get("tolerance", 0.001)),
            ),
            rollout=RolloutConfig(
                replicas=int(r_raw.get("replicas", 8)),
                max_surge=int(r_raw.get("max_surge", 1)),
                max_unavailable=int(r_raw.get("max_unavailable", 1)),
                requests_per_step=int(r_raw.get("requests_per_step", 500)),
                attestation_overhead_sec=float(r_raw.get("attestation_overhead_sec", 4.0)),
                base_step_sec=float(r_raw.get("base_step_sec", 30.0)),
            ),
            drift=DriftConfig(
                psi_threshold=float(d_raw.get("psi_threshold", 0.20)),
                num_bins=int(d_raw.get("num_bins", 10)),
            ),
        )
    except (TypeError, ValueError) as exc:
        raise PolicyError(f"invalid policy field value: {exc}") from exc

    policy.validate()
    return policy

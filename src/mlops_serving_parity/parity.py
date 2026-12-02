"""Three-way training-vs-serving feature parity referee breaking two-way symmetry.

A two-way check (|batch - serving| > tol) detects disagreement but is mathematically
symmetric: it cannot tell whether the batch SQL/PySpark pipeline drifted, the online
serving container drifted, or both drifted in the same direction (silent masking).
Evaluating both against a declarative immutable FeatureSpec referee resolves blame
unambiguously.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from mlops_serving_parity.config import ParityConfig

VERDICTS = ("parity_ok", "serving_drift", "batch_drift", "both_drifted")


@dataclass(frozen=True)
class FeatureParityRecord:
    """Single entity evaluated across declarative spec, batch SQL, and online serving."""

    entity_id: str
    spec_value: float
    batch_value: float
    serving_value: float
    ground_truth: str
    two_way_detected: bool
    referee_verdict: str


@dataclass(frozen=True)
class ParityAuditResult:
    """Summary comparing two-way symmetric checks against three-way referee attribution."""

    num_entities: int
    tolerance: float
    verdict_counts: dict[str, int]
    drifted_entities: int
    two_way_detected_count: int
    two_way_silent_masked_count: int
    two_way_blame_accuracy_pct: float
    referee_blame_accuracy_pct: float
    records: tuple[FeatureParityRecord, ...]


def classify_three_way(
    spec_val: float,
    batch_val: float,
    serving_val: float,
    tolerance: float,
) -> str:
    """Attribute feature parity verdict unambiguously against the declarative spec."""
    batch_err = abs(batch_val - spec_val) > tolerance
    serving_err = abs(serving_val - spec_val) > tolerance
    if not batch_err and not serving_err:
        return "parity_ok"
    if serving_err and not batch_err:
        return "serving_drift"
    if batch_err and not serving_err:
        return "batch_drift"
    return "both_drifted"


def run_three_way_parity_audit(config: ParityConfig, seed: int = 42) -> ParityAuditResult:
    """Simulate a 300-entity feature parity audit across four drift fault modes."""
    rng = random.Random(seed)
    records: list[FeatureParityRecord] = []
    counts = {v: 0 for v in VERDICTS}

    # Partition entities cleanly across: 60% parity_ok, 18% serving_drift,
    # 14% batch_drift, 8% both_drifted (shared upstream bug silently masking 2-way).
    n = config.num_entities
    n_serv = int(round(n * 0.18))
    n_batch = int(round(n * 0.14))
    n_both = int(round(n * 0.08))
    n_ok = n - n_serv - n_batch - n_both

    modes = (
        ["parity_ok"] * n_ok
        + ["serving_drift"] * n_serv
        + ["batch_drift"] * n_batch
        + ["both_drifted"] * n_both
    )
    rng.shuffle(modes)

    two_way_detected = 0
    two_way_silent_masked = 0
    referee_correct = 0

    for idx, mode in enumerate(modes):
        base_raw = rng.uniform(1.0, 200.0)
        # Declarative spec: log1p(base_raw) rounded to 6 decimals.
        spec_val = round(math.log1p(base_raw), 6)

        if mode == "parity_ok":
            batch_val = round(spec_val + rng.uniform(-0.0002, 0.0002), 6)
            serving_val = round(spec_val + rng.uniform(-0.0002, 0.0002), 6)
        elif mode == "serving_drift":
            # Online container uses natural log(x) instead of log1p(x).
            batch_val = round(spec_val + rng.uniform(-0.0002, 0.0002), 6)
            serving_val = round(math.log(base_raw), 6)
        elif mode == "batch_drift":
            # Batch SQL job truncates decimals before log1p.
            batch_val = round(math.log1p(math.floor(base_raw)) + 0.045, 6)
            serving_val = round(spec_val + rng.uniform(-0.0002, 0.0002), 6)
        else:
            # Shared upstream bug: both batch and serving drift identically by +0.18!
            # Two-way check sees |batch - serving| <= tol -> silent mask!
            shared_shift = 0.18
            batch_val = round(spec_val + shared_shift, 6)
            serving_val = round(spec_val + shared_shift + rng.uniform(-0.0001, 0.0001), 6)

        two_way_flag = abs(batch_val - serving_val) > config.tolerance
        verdict = classify_three_way(spec_val, batch_val, serving_val, config.tolerance)
        counts[verdict] += 1

        if mode != "parity_ok":
            if two_way_flag:
                two_way_detected += 1
            else:
                two_way_silent_masked += 1
            if verdict == mode:
                referee_correct += 1

        records.append(
            FeatureParityRecord(
                entity_id=f"ent_{idx:04d}",
                spec_value=spec_val,
                batch_value=batch_val,
                serving_value=serving_val,
                ground_truth=mode,
                two_way_detected=two_way_flag,
                referee_verdict=verdict,
            )
        )

    drifted = n - n_ok
    referee_acc = round(100.0 * referee_correct / drifted, 2) if drifted else 100.0
    # Two-way comparison is symmetric: it can never name which side drifted -> 0.0% blame accuracy.
    two_way_blame_acc = 0.0

    return ParityAuditResult(
        num_entities=n,
        tolerance=config.tolerance,
        verdict_counts=counts,
        drifted_entities=drifted,
        two_way_detected_count=two_way_detected,
        two_way_silent_masked_count=two_way_silent_masked,
        two_way_blame_accuracy_pct=two_way_blame_acc,
        referee_blame_accuracy_pct=referee_acc,
        records=tuple(records),
    )

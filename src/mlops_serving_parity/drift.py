"""Global vs covariate-stratified Population Stability Index (PSI) drift auditing.

Demonstrates how naive global PSI fires false alarms under harmless traffic-mix shifts
(e.g., mobile share rising from 40% to 75% while conditional feature distributions are
unchanged), whereas covariate-stratified PSI separates benign mix shift from real drift.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from mlops_serving_parity.config import DriftConfig


@dataclass(frozen=True)
class DriftWindowResult:
    """Comparison of global PSI vs covariate-stratified PSI on one evaluation window."""

    window_id: str
    is_true_drift: bool
    global_psi: float
    stratified_psi: float
    global_alerted: bool
    stratified_alerted: bool


@dataclass(frozen=True)
class DriftComparison:
    """Aggregate false-alarm rate and true-drift recall across 40 evaluation windows."""

    benign_mix_windows: int
    true_drift_windows: int
    global_false_alarm_rate_pct: float
    stratified_false_alarm_rate_pct: float
    global_true_drift_recall_pct: float
    stratified_true_drift_recall_pct: float
    mean_benign_global_psi: float
    mean_benign_stratified_psi: float
    windows: tuple[DriftWindowResult, ...]


def compute_psi(baseline: list[float], current: list[float], num_bins: int = 10) -> float:
    """Compute Population Stability Index using baseline quantile edges."""
    if not baseline or not current:
        return 0.0
    ordered = sorted(baseline)
    n_b = len(ordered)
    edges = [ordered[int(i * (n_b - 1) / num_bins)] for i in range(1, num_bins)]

    def _hist(vals: list[float]) -> list[float]:
        counts = [0] * num_bins
        for v in vals:
            idx = 0
            while idx < len(edges) and v > edges[idx]:
                idx += 1
            counts[idx] += 1
        total = len(vals)
        return [max(1e-4, c / total) for c in counts]

    p_base = _hist(baseline)
    p_curr = _hist(current)
    psi = sum((c - b) * math.log(c / b) for b, c in zip(p_base, p_curr))
    return round(max(0.0, psi), 4)


def compute_stratified_psi(
    base_strata: dict[str, list[float]],
    curr_strata: dict[str, list[float]],
    num_bins: int = 10,
) -> float:
    """Compute sample-weighted PSI within each traffic stratum (mobile, desktop)."""
    total_curr = sum(len(v) for v in curr_strata.values())
    if total_curr == 0:
        return 0.0
    weighted = 0.0
    for stratum, curr_vals in curr_strata.items():
        base_vals = base_strata.get(stratum, [])
        if curr_vals and base_vals:
            weighted += (len(curr_vals) / total_curr) * compute_psi(
                base_vals, curr_vals, num_bins=num_bins
            )
    return round(weighted, 4)


def evaluate_mix_shift_vs_drift(config: DriftConfig, seed: int = 42) -> DriftComparison:
    """Benchmark global vs stratified PSI over 20 benign mix shifts and 20 true drifts."""
    rng = random.Random(seed)
    n_samples = 600

    # Baseline: 40% mobile (mean=20, sd=4), 60% desktop (mean=55, sd=5).
    base_mobile = [rng.gauss(20.0, 4.0) for _ in range(int(n_samples * 0.40))]
    base_desktop = [rng.gauss(55.0, 5.0) for _ in range(int(n_samples * 0.60))]
    base_all = base_mobile + base_desktop
    base_strata = {"mobile": base_mobile, "desktop": base_desktop}

    results: list[DriftWindowResult] = []
    benign_g_alerts = 0
    benign_s_alerts = 0
    drift_g_alerts = 0
    drift_s_alerts = 0
    benign_g_psis: list[float] = []
    benign_s_psis: list[float] = []

    # 20 benign traffic-mix shift windows (mobile share jumps to 75%, distributions intact).
    for i in range(20):
        curr_m = [rng.gauss(20.0, 4.0) for _ in range(int(n_samples * 0.75))]
        curr_d = [rng.gauss(55.0, 5.0) for _ in range(int(n_samples * 0.25))]
        g_psi = compute_psi(base_all, curr_m + curr_d, num_bins=config.num_bins)
        s_psi = compute_stratified_psi(
            base_strata, {"mobile": curr_m, "desktop": curr_d}, num_bins=config.num_bins
        )
        g_al = g_psi >= config.psi_threshold
        s_al = s_psi >= config.psi_threshold
        benign_g_alerts += int(g_al)
        benign_s_alerts += int(s_al)
        benign_g_psis.append(g_psi)
        benign_s_psis.append(s_psi)
        results.append(
            DriftWindowResult(f"mix_{i:02d}", False, g_psi, s_psi, g_al, s_al)
        )

    # 20 true feature-drift windows (same 40/60 mix, but mobile & desktop shift +7.5).
    for i in range(20):
        curr_m = [rng.gauss(27.5, 4.0) for _ in range(int(n_samples * 0.40))]
        curr_d = [rng.gauss(62.5, 5.0) for _ in range(int(n_samples * 0.60))]
        g_psi = compute_psi(base_all, curr_m + curr_d, num_bins=config.num_bins)
        s_psi = compute_stratified_psi(
            base_strata, {"mobile": curr_m, "desktop": curr_d}, num_bins=config.num_bins
        )
        g_al = g_psi >= config.psi_threshold
        s_al = s_psi >= config.psi_threshold
        drift_g_alerts += int(g_al)
        drift_s_alerts += int(s_al)
        results.append(
            DriftWindowResult(f"drift_{i:02d}", True, g_psi, s_psi, g_al, s_al)
        )

    return DriftComparison(
        benign_mix_windows=20,
        true_drift_windows=20,
        global_false_alarm_rate_pct=round(100.0 * benign_g_alerts / 20.0, 2),
        stratified_false_alarm_rate_pct=round(100.0 * benign_s_alerts / 20.0, 2),
        global_true_drift_recall_pct=round(100.0 * drift_g_alerts / 20.0, 2),
        stratified_true_drift_recall_pct=round(100.0 * drift_s_alerts / 20.0, 2),
        mean_benign_global_psi=round(sum(benign_g_psis) / len(benign_g_psis), 4),
        mean_benign_stratified_psi=round(sum(benign_s_psis) / len(benign_s_psis), 4),
        windows=tuple(results),
    )

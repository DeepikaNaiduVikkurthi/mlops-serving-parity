"""Run all four deterministic MLOps parity, attestation, and drift experiments."""

from __future__ import annotations

from experiments import (
    exp1_three_way_parity,
    exp2_gke_rollout_exposure,
    exp3_psi_mix_shift_false_alarms,
    exp4_rollout_surge_tradeoff,
)


def main() -> int:
    r1 = exp1_three_way_parity.run_experiment()
    r2 = exp2_gke_rollout_exposure.run_experiment()
    r3 = exp3_psi_mix_shift_false_alarms.run_experiment()
    r4 = exp4_rollout_surge_tradeoff.run_experiment()
    print(
        f"Exp1: 3-way acc={r1['referee_blame_accuracy_pct']}% "
        f"vs 2-way={r1['two_way_blame_accuracy_pct']}% (masked={r1['two_way_silent_masked_count']})"
    )
    print(
        f"Exp2: alias exposed={r2['corrupted_alias_unattested_requests']} "
        f"({r2['corrupted_alias_exposure_pct']}%) | gated=0 | "
        f"clean overhead=+{r2['clean_attestation_overhead_pct']}%"
    )
    print(
        f"Exp3: global FAR={r3['global_false_alarm_rate_pct']}% "
        f"(PSI={r3['mean_benign_global_psi']}) vs stratified FAR="
        f"{r3['stratified_false_alarm_rate_pct']}% (PSI={r3['mean_benign_stratified_psi']})"
    )
    print(
        f"Exp4: step-1 blast {r4['conservative_step1_blast']} -> {r4['aggressive_step1_blast']} "
        f"({r4['step1_blast_multiplier']}x)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

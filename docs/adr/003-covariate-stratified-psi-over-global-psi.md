# ADR-003: Covariate-Stratified PSI Over Global Unstratified PSI

- **Status**: Accepted
- **Date**: 2026-12-02

## Context
Global Population Stability Index (PSI) pools heterogeneous traffic segments (`mobile` vs `desktop`). When mobile traffic share jumps from `40%` to `75%` with zero change in conditional feature distributions, naive global PSI averages `0.5562` and triggers a `100.00%` false-alarm rate across 20 benign mix-shift windows.

## Decision
Compute sample-weighted PSI within each declared covariate stratum (`compute_stratified_psi`) before firing model-monitoring alerts.

## Consequences
- **Positive**: Benign mix-shift false alarms drop from `100.00%` to `0.00%` (mean benign PSI `0.0676`) while maintaining `100.00%` recall on true feature-drift windows.
- **Negative**: Requires logging stratum keys (`device_type`, `region`, etc.) alongside feature payloads in online inference telemetry.

# ADR-001: Three-Way Declarative Referee Breaks Two-Way Parity Symmetry

- **Status**: Accepted
- **Date**: 2026-12-02

## Context
Two-way training-vs-serving parity tests (`|batch - serving| > tol`) are mathematically symmetric: when they trigger, engineers cannot tell whether the batch SQL/PySpark pipeline drifted or the online serving container drifted (`0.00%` blame attribution). Worse, when a shared upstream bug shifts both batch and serving identically, two-way checks silently pass (`24` masked entities out of `120` drifted entities).

## Decision
Introduce a declarative immutable `FeatureSpec` reference as a third party and classify every entity into `parity_ok`, `serving_drift`, `batch_drift`, or `both_drifted`.

## Consequences
- **Positive**: Blame attribution accuracy rises from `0.00%` to `100.00%` across `300` audited entities, and all `24` shared-bug silent masks are exposed.
- **Negative**: Teams must maintain a versioned declarative reference transform alongside batch SQL and online serving code.

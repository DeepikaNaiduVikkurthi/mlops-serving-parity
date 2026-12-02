# ADR-002: In-Process SHA-256 Weight & Schema Attestation in GKE Readiness Probes

- **Status**: Accepted
- **Date**: 2026-12-02

## Context
An MLflow or Vertex AI Model Registry alias (`production -> v2`) only records metadata in the registry. During a GKE `RollingUpdate` (`8` replicas), if a pod mounts a stale weight cache or reordered preprocessing schema, registry-alias-only promotion routes `1,250` of `2,000` requests (`62.50%`) to unattested pods.

## Decision
Compute canonical SHA-256 digests of both the loaded model weights and ordered feature schema inside the serving process and enforce equality against the signed manifest inside the GKE readiness probe before admitting traffic.

## Consequences
- **Positive**: Cuts unattested request exposure on corrupted rollouts from `1,250` requests (`62.50%`) to `0` requests, halting at step `1` with `2` pods blocked.
- **Negative / Uncomfortable Trade-off**: Clean rollouts incur a `13.33%` deployment latency overhead (`120.0 s` to `136.0 s`) from cryptographic digest verification on every pod startup.

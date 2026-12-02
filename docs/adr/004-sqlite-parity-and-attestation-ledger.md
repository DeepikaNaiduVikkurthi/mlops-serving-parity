# ADR-004: SQLite Parity and Rollout Attestation Audit Ledger

- **Status**: Accepted
- **Date**: 2026-12-02

## Context
Incident postmortems require querying both entity-level feature parity verdicts and step-level GKE rollout exposure counts from a single immutable audit record.

## Decision
Persist both `feature_parity_checks` and `rollout_attestations` into a relational SQLite ledger (`sql/schema.sql`) with analytical views (`v_parity_verdict_counts`, `v_rollout_exposure_summary`) verified for exact Python-to-SQL parity in CI.

## Consequences
- **Positive**: Enables deterministic postmortem SQL queries and schema-compatible export to BigQuery or Cloud SQL.
- **Negative**: High-volume production inference should sample parity checks (e.g., 1% of traffic) rather than logging every request synchronously.

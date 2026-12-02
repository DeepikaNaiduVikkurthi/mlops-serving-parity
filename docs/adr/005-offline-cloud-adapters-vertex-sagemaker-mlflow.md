# ADR-005: Validation-Before-Import Adapters for MLflow, Vertex AI, and AWS SageMaker

- **Status**: Accepted
- **Date**: 2026-12-02

## Context
Cross-cloud MLOps workflows span MLflow, GCP Vertex AI, and AWS SageMaker, yet pulling all three cloud SDKs into unit test environments slows CI and blocks offline reproducibility.

## Decision
Keep the core parity referee, SHA-256 rollout simulator, and stratified PSI engine 100% Python standard library. Isolate `mlflow`, `google.cloud.aiplatform`, and `boto3` inside `src/mlops_serving_parity/adapters.py` with strict SHA-256 and URI validation executed before optional imports.

## Consequences
- **Positive**: Full 70-test suite and 4 experiments run offline in seconds with `96.76%` line coverage while still verifying cloud-adapter contracts.
- **Negative**: Live cloud deployment requires installing the optional `[mlops]` extra with cloud credentials configured.

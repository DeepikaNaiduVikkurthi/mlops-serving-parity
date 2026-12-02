<p align="center">
  <img src="docs/assets/hero.svg" alt="mlops-serving-parity hero banner" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/deepikanaiduv/mlops-serving-parity/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/deepikanaiduv/mlops-serving-parity/ci.yml?branch=main&label=CI&style=flat-square" alt="CI" /></a>
  <img src="https://img.shields.io/badge/tests-70%20passing-16a34a?style=flat-square" alt="Tests" />
  <img src="https://img.shields.io/badge/coverage-96.76%25-2563eb?style=flat-square" alt="Coverage" />
  <img src="https://img.shields.io/badge/python-3.11%20%7C%203.12-3776ab?style=flat-square" alt="Python" />
  <img src="https://img.shields.io/badge/license-MIT-64748b?style=flat-square" alt="License" />
</p>

# mlops-serving-parity

**Three-way training-serving feature parity referee, cryptographic SHA-256 GKE rollout attestation, and covariate-stratified PSI drift auditing.**

Two-way training-vs-serving parity checks are mathematically symmetric: they detect disagreement yet cannot name which side drifted (`0.00%` blame attribution) and silently miss shared upstream bugs (`24` masked entities out of `120` drifted entities). Similarly, an MLflow or Vertex AI Model Registry alias cannot prove that a running GKE container loaded the signed weight artifact and ordered preprocessing schema: on an 8-replica `RollingUpdate`, registry-alias-only promotion exposes `1,250` of `2,000` requests (`62.50%`) to a corrupted artifact. Finally, naive global PSI fires a `100.00%` false-alarm rate under harmless mobile/desktop traffic-mix shifts (`0.5562` mean PSI).

`mlops-serving-parity` resolves all three failure modes in a deterministic, zero-dependency core with a SQLite audit ledger (`sql/parity_views.sql`), validation-before-import adapters for MLflow, Vertex AI, and AWS SageMaker, and an optional Streamlit explorer.

## Core Impossibilities & Headline Results

All figures below are generated deterministically (`seed=42`, `300` entities, `8` GKE replicas, `40` drift windows) and machine-verified against [`docs/metrics.json`](docs/metrics.json) in CI (`70` tests passing, `96.76%` line coverage).

| Audit Dimension | Naive / Unverified Baseline | Guarded / Attested Engine | Key Trade-off / Boundary |
| :--- | :--- | :--- | :--- |
| **Feature Parity (Exp 1)** | 2-way symmetric: `0.00%` blame acc, `24` masked | 3-way referee: `100.00%` blame acc (`120` drifted) | Requires declarative `FeatureSpec` reference |
| **GKE Rollout (Exp 2)** | Registry alias only: `1,250` / `2,000` exposed (`62.50%`) | SHA-256 readiness gate: `0` exposed (halted step 1) | Clean deploy adds `13.33%` (`120.0 s` to `136.0 s`) |
| **PSI Drift (Exp 3)** | Global PSI: `100.00%` benign FAR (`0.5562` PSI) | Stratified PSI: `0.00%` FAR (`0.0676` PSI), `100.00%` recall | Requires logging traffic stratum key |
| **Surge Velocity (Exp 4)** | `S1/U0` clean `272.0 s`, step-1 blast `62` reqs | `S4/U2` clean `68.0 s`, step-1 blast `375` reqs | Aggressive surge multiplies blast radius `6.05x` without gate |

<p align="center">
  <img src="docs/assets/rollout_surge_chart.png" alt="GKE maxSurge clean deploy latency vs unattested blast radius" width="48%" />
  <img src="docs/assets/psi_comparison_chart.png" alt="Global PSI vs covariate-stratified PSI across mix shift and true drift" width="48%" />
</p>

## Architecture

<p align="center">
  <img src="docs/assets/architecture.svg" alt="mlops-serving-parity architecture diagram" width="100%" />
</p>

## Quickstart

```bash
# Run the full 3-way parity, GKE rollout attestation, and stratified PSI audit
PYTHONPATH=src python3 -m mlops_serving_parity.cli audit --compare

# Gate CI on cryptographic rollout attestation (exits 2 on alias-only, 0 on SHA-256 gate)
PYTHONPATH=src python3 -m mlops_serving_parity.cli audit --gate-mode registry_alias_only
PYTHONPATH=src python3 -m mlops_serving_parity.cli audit --gate-mode sha256_readiness_gate

# Persist entity parity verdicts and rollout steps to SQLite
PYTHONPATH=src python3 -m mlops_serving_parity.cli audit --sqlite-out reports/mlops.db

# Run full verification (hygiene, lint, 70 tests, anchored numbers)
make verify
```

## Experiments & ADRs

- **Experiment 1** ([`experiments/exp1_three_way_parity.py`](experiments/exp1_three_way_parity.py)): 2-way symmetric parity vs. 3-way declarative referee across `300` entities.
- **Experiment 2** ([`experiments/exp2_gke_rollout_exposure.py`](experiments/exp2_gke_rollout_exposure.py)): Corrupted rollout exposure (`1,250` vs `0`) and clean-deploy SHA-256 latency overhead (`13.33%`).
- **Experiment 3** ([`experiments/exp3_psi_mix_shift_false_alarms.py`](experiments/exp3_psi_mix_shift_false_alarms.py)): Global vs. covariate-stratified PSI across 20 benign mix-shift and 20 true-drift windows.
- **Experiment 4** ([`experiments/exp4_rollout_surge_tradeoff.py`](experiments/exp4_rollout_surge_tradeoff.py)): GKE `maxSurge`/`maxUnavailable` sweep showing `6.05x` step-1 blast amplification.
- **ADRs**: [001 Three-Way Referee](docs/adr/001-three-way-referee-breaks-parity-symmetry.md) | [002 SHA-256 Readiness Gate](docs/adr/002-in-process-sha256-weight-schema-attestation.md) | [003 Stratified PSI](docs/adr/003-covariate-stratified-psi-over-global-psi.md) | [004 SQLite Ledger](docs/adr/004-sqlite-parity-and-attestation-ledger.md) | [005 Cloud Adapters](docs/adr/005-offline-cloud-adapters-vertex-sagemaker-mlflow.md).
- **Static Dashboard**: [`docs/index.html`](docs/index.html) (zero-JS, zero-CDN).

## License

MIT License. See [`LICENSE`](LICENSE).

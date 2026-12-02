# Changelog

All notable changes to `mlops-serving-parity` are documented in this file.

## [1.0.0] - 2026-12-02
- Added 5 Architecture Decision Records (`docs/adr/001` through `005`).
- Added visual evidence pipeline (`docs/assets/hero.svg`, `docs/assets/architecture.svg`, `docs/assets/rollout_surge_chart.png`, `docs/assets/psi_comparison_chart.png`, `assets/social-preview.png`) and zero-JS static dashboard (`docs/index.html`).
- Verified all 23 anchored receipts in `README.md` against `docs/metrics.json`.

## [0.3.0] - 2026-12-02
- Added metrics collector (`tools/collect_metrics.py`), anchored numbers checker (`tools/check_numbers.py`), and GitHub Actions CI matrix (Python 3.11 and 3.12).

## [0.2.0] - 2026-12-02
- Added 4 deterministic MLOps experiments (`exp1_three_way_parity`, `exp2_gke_rollout_exposure`, `exp3_psi_mix_shift_false_alarms`, `exp4_rollout_surge_tradeoff`) and committed JSON results.

## [0.1.0] - 2026-12-02
- Initial release: 3-way feature parity referee, SHA-256 weight/schema GKE rollout simulator, covariate-stratified PSI auditor, SQLite ledger, MLflow/Vertex AI/SageMaker adapters, Streamlit explorer, CLI, and 70 tests.

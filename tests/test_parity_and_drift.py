"""Unit and property tests for 3-way feature parity referee and stratified PSI."""

from __future__ import annotations

import unittest

from mlops_serving_parity.config import DriftConfig, ParityConfig
from mlops_serving_parity.drift import (
    compute_psi,
    compute_stratified_psi,
    evaluate_mix_shift_vs_drift,
)
from mlops_serving_parity.parity import classify_three_way, run_three_way_parity_audit


class TestParityAndDrift(unittest.TestCase):
    def test_classify_three_way_all_four_verdicts(self) -> None:
        self.assertEqual(classify_three_way(1.0, 1.0001, 0.9999, 0.001), "parity_ok")
        self.assertEqual(classify_three_way(1.0, 1.0001, 1.05, 0.001), "serving_drift")
        self.assertEqual(classify_three_way(1.0, 1.05, 1.0001, 0.001), "batch_drift")
        self.assertEqual(classify_three_way(1.0, 1.18, 1.18, 0.001), "both_drifted")

    def test_three_way_audit_default_seed(self) -> None:
        res = run_three_way_parity_audit(ParityConfig(num_entities=300, tolerance=0.001), seed=42)
        self.assertEqual(res.num_entities, 300)
        self.assertEqual(res.drifted_entities, 120)
        self.assertEqual(res.two_way_silent_masked_count, 24)
        self.assertEqual(res.two_way_blame_accuracy_pct, 0.0)
        self.assertEqual(res.referee_blame_accuracy_pct, 100.0)
        self.assertEqual(sum(res.verdict_counts.values()), 300)

    def test_compute_psi_empty_and_identical(self) -> None:
        self.assertEqual(compute_psi([], [1.0, 2.0]), 0.0)
        vals = [float(i) for i in range(100)]
        self.assertAlmostEqual(compute_psi(vals, vals, num_bins=10), 0.0, places=4)

    def test_compute_stratified_psi_empty(self) -> None:
        self.assertEqual(compute_stratified_psi({"a": [1.0]}, {}), 0.0)

    def test_mix_shift_vs_drift_default_seed(self) -> None:
        comp = evaluate_mix_shift_vs_drift(DriftConfig(psi_threshold=0.20, num_bins=10), seed=42)
        self.assertEqual(comp.benign_mix_windows, 20)
        self.assertEqual(comp.true_drift_windows, 20)
        self.assertGreaterEqual(comp.global_false_alarm_rate_pct, 90.0)
        self.assertLessEqual(comp.stratified_false_alarm_rate_pct, 5.0)
        self.assertEqual(comp.stratified_true_drift_recall_pct, 100.0)
        self.assertGreater(comp.mean_benign_global_psi, comp.mean_benign_stratified_psi * 4.0)


def _make_parity_seed_test(seed: int):
    def _test(self: unittest.TestCase) -> None:
        res = run_three_way_parity_audit(ParityConfig(num_entities=150, tolerance=0.001), seed=seed)
        self.assertEqual(res.referee_blame_accuracy_pct, 100.0)
        self.assertEqual(res.two_way_blame_accuracy_pct, 0.0)
        self.assertGreater(res.two_way_silent_masked_count, 0)

    return _test


def _make_drift_seed_test(seed: int):
    def _test(self: unittest.TestCase) -> None:
        comp = evaluate_mix_shift_vs_drift(DriftConfig(psi_threshold=0.20, num_bins=10), seed=seed)
        self.assertGreater(comp.global_false_alarm_rate_pct, comp.stratified_false_alarm_rate_pct)
        self.assertEqual(comp.stratified_true_drift_recall_pct, 100.0)

    return _test


for _s in range(1, 21):
    setattr(TestParityAndDrift, f"test_parity_seed_{_s:02d}", _make_parity_seed_test(_s))
for _s in range(1, 11):
    setattr(TestParityAndDrift, f"test_drift_seed_{_s:02d}", _make_drift_seed_test(_s))


if __name__ == "__main__":
    unittest.main()

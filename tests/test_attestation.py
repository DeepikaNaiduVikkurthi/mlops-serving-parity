"""Unit and property tests for SHA-256 weight/schema attestation and GKE rollouts."""

from __future__ import annotations

import unittest

from mlops_serving_parity.attestation import (
    compute_artifact_digest,
    simulate_gke_rollout,
    verify_pod_attestation,
)
from mlops_serving_parity.config import RolloutConfig


class TestAttestation(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = RolloutConfig(
            replicas=8,
            max_surge=1,
            max_unavailable=1,
            requests_per_step=500,
            attestation_overhead_sec=4.0,
            base_step_sec=30.0,
        )
        self.expected = compute_artifact_digest(b"w-v2", ("f1", "f2", "f3"))
        self.bad_weight = compute_artifact_digest(b"w-stale", ("f1", "f2", "f3"))
        self.bad_schema = compute_artifact_digest(b"w-v2", ("f1", "f3", "f2"))

    def test_digest_determinism_and_schema_order_sensitivity(self) -> None:
        m2 = compute_artifact_digest(b"w-v2", ("f1", "f2", "f3"))
        self.assertEqual(self.expected, m2)
        self.assertTrue(verify_pod_attestation(self.expected, m2))
        self.assertFalse(verify_pod_attestation(self.expected, self.bad_weight))
        self.assertFalse(verify_pod_attestation(self.expected, self.bad_schema))

    def test_corrupted_rollout_alias_only_exposes_traffic(self) -> None:
        sim = simulate_gke_rollout(
            self.cfg,
            expected_manifest=self.expected,
            loaded_manifest=self.bad_weight,
            require_sha256_gate=False,
        )
        self.assertTrue(sim.rollout_completed)
        self.assertIsNone(sim.rollout_halted_at_step)
        self.assertEqual(sim.unattested_requests, 1250)
        self.assertAlmostEqual(sim.unattested_exposure_pct, 62.50, places=2)

    def test_corrupted_rollout_sha256_gate_blocks_zero_exposure(self) -> None:
        sim = simulate_gke_rollout(
            self.cfg,
            expected_manifest=self.expected,
            loaded_manifest=self.bad_schema,
            require_sha256_gate=True,
        )
        self.assertFalse(sim.rollout_completed)
        self.assertEqual(sim.rollout_halted_at_step, 1)
        self.assertEqual(sim.unattested_requests, 0)
        self.assertEqual(sim.total_blocked_pods, 2)

    def test_clean_rollout_has_attestation_latency_overhead(self) -> None:
        sim_alias = simulate_gke_rollout(
            self.cfg,
            expected_manifest=self.expected,
            loaded_manifest=self.expected,
            require_sha256_gate=False,
        )
        sim_gated = simulate_gke_rollout(
            self.cfg,
            expected_manifest=self.expected,
            loaded_manifest=self.expected,
            require_sha256_gate=True,
        )
        self.assertTrue(sim_alias.rollout_completed)
        self.assertTrue(sim_gated.rollout_completed)
        self.assertEqual(sim_alias.unattested_requests, 0)
        self.assertEqual(sim_gated.unattested_requests, 0)
        self.assertGreater(sim_gated.total_rollout_sec, sim_alias.total_rollout_sec)


def _make_surge_test(surge: int, unavail: int):
    def _test(self: unittest.TestCase) -> None:
        cfg = RolloutConfig(replicas=8, max_surge=surge, max_unavailable=unavail)
        exp = compute_artifact_digest(b"good", ("a", "b"))
        bad = compute_artifact_digest(b"bad", ("a", "b"))
        sim_alias = simulate_gke_rollout(
            cfg, expected_manifest=exp, loaded_manifest=bad, require_sha256_gate=False
        )
        sim_gated = simulate_gke_rollout(
            cfg, expected_manifest=exp, loaded_manifest=bad, require_sha256_gate=True
        )
        self.assertGreater(sim_alias.unattested_requests, 0)
        self.assertEqual(sim_gated.unattested_requests, 0)

    return _test


for _sg in (1, 2, 4):
    for _un in (0, 1, 2):
        setattr(TestAttestation, f"test_surge_{_sg}_unavail_{_un}", _make_surge_test(_sg, _un))


if __name__ == "__main__":
    unittest.main()

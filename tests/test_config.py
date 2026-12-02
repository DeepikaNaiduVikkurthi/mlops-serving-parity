"""Unit tests for ParityPolicy schema loading and validation."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from mlops_serving_parity.config import (
    DriftConfig,
    ParityConfig,
    ParityPolicy,
    PolicyError,
    RolloutConfig,
    load_policy,
)

ROOT = Path(__file__).resolve().parents[1]


class TestConfig(unittest.TestCase):
    def test_load_default_policy(self) -> None:
        p = load_policy(ROOT / "config" / "default_policy.json")
        self.assertEqual(p.seed, 42)
        self.assertEqual(p.parity.num_entities, 300)
        self.assertEqual(p.rollout.replicas, 8)
        self.assertAlmostEqual(p.drift.psi_threshold, 0.20)

    def test_missing_file_raises(self) -> None:
        with self.assertRaises(PolicyError):
            load_policy("/nonexistent/policy.json")

    def test_invalid_json_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fp = Path(tmp) / "bad.json"
            fp.write_text("{bad", encoding="utf-8")
            with self.assertRaises(PolicyError):
                load_policy(fp)

    def test_non_dict_root_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fp = Path(tmp) / "arr.json"
            fp.write_text("[1, 2]", encoding="utf-8")
            with self.assertRaises(PolicyError):
                load_policy(fp)

    def test_non_dict_section_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fp = Path(tmp) / "sec.json"
            fp.write_text(json.dumps({"rollout": "bad"}), encoding="utf-8")
            with self.assertRaises(PolicyError):
                load_policy(fp)

    def test_invalid_field_type_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fp = Path(tmp) / "typ.json"
            fp.write_text(json.dumps({"seed": "abc"}), encoding="utf-8")
            with self.assertRaises(PolicyError):
                load_policy(fp)

    def test_negative_seed_raises(self) -> None:
        with self.assertRaises(PolicyError):
            ParityPolicy(seed=-1).validate()

    def test_invalid_parity_bounds(self) -> None:
        with self.assertRaises(PolicyError):
            ParityPolicy(parity=ParityConfig(num_entities=5)).validate()
        with self.assertRaises(PolicyError):
            ParityPolicy(parity=ParityConfig(tolerance=0.0)).validate()

    def test_invalid_rollout_bounds(self) -> None:
        with self.assertRaises(PolicyError):
            ParityPolicy(rollout=RolloutConfig(replicas=1)).validate()
        with self.assertRaises(PolicyError):
            ParityPolicy(rollout=RolloutConfig(replicas=8, max_surge=9)).validate()
        with self.assertRaises(PolicyError):
            ParityPolicy(rollout=RolloutConfig(replicas=8, max_unavailable=8)).validate()
        with self.assertRaises(PolicyError):
            ParityPolicy(rollout=RolloutConfig(max_surge=0, max_unavailable=0)).validate()
        with self.assertRaises(PolicyError):
            ParityPolicy(rollout=RolloutConfig(requests_per_step=5)).validate()
        with self.assertRaises(PolicyError):
            ParityPolicy(rollout=RolloutConfig(base_step_sec=0.0)).validate()

    def test_invalid_drift_bounds(self) -> None:
        with self.assertRaises(PolicyError):
            ParityPolicy(drift=DriftConfig(psi_threshold=0.0)).validate()
        with self.assertRaises(PolicyError):
            ParityPolicy(drift=DriftConfig(num_bins=2)).validate()

    def test_with_overrides(self) -> None:
        p = ParityPolicy().with_overrides(seed=7, max_surge=2, max_unavailable=0, tolerance=0.005)
        self.assertEqual(p.seed, 7)
        self.assertEqual(p.rollout.max_surge, 2)
        self.assertEqual(p.rollout.max_unavailable, 0)
        self.assertAlmostEqual(p.parity.tolerance, 0.005)


if __name__ == "__main__":
    unittest.main()

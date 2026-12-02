"""Tests for SQLite parity/attestation ledger, SQL view parity, and CLI exit codes."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from mlops_serving_parity.attestation import compute_artifact_digest, simulate_gke_rollout
from mlops_serving_parity.cli import main
from mlops_serving_parity.config import load_policy
from mlops_serving_parity.parity import run_three_way_parity_audit
from mlops_serving_parity.storage import (
    persist_audit_ledger,
    query_rollout_exposure,
    query_verdict_counts,
)

ROOT = Path(__file__).resolve().parents[1]


class TestStorageAndCLI(unittest.TestCase):
    def test_persist_and_sql_view_parity(self) -> None:
        policy = load_policy(ROOT / "config" / "default_policy.json")
        parity_res = run_three_way_parity_audit(policy.parity, seed=policy.seed)
        exp_m = compute_artifact_digest(b"w1", ("a", "b"))
        bad_m = compute_artifact_digest(b"w2", ("a", "b"))
        s1 = simulate_gke_rollout(
            policy.rollout,
            expected_manifest=exp_m,
            loaded_manifest=bad_m,
            require_sha256_gate=False,
        )
        s2 = simulate_gke_rollout(
            policy.rollout, expected_manifest=exp_m, loaded_manifest=bad_m, require_sha256_gate=True
        )

        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "mlops.db"
            persist_audit_ledger(parity_res, [s1, s2], db, run_id="r1", seed=42)
            persist_audit_ledger(parity_res, [s1, s2], db, run_id="r1", seed=42)
            v_counts = query_verdict_counts(db, "r1")
            exp_rows = query_rollout_exposure(db, "r1")

        self.assertEqual(v_counts, parity_res.verdict_counts)
        self.assertEqual(len(exp_rows), 2)
        by_mode = {r["policy_mode"]: r for r in exp_rows}
        self.assertEqual(by_mode["registry_alias_only"]["total_unattested_requests"], 1250)
        self.assertEqual(by_mode["sha256_readiness_gate"]["total_unattested_requests"], 0)

    def test_cli_compare(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["audit", "--compare"])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("3-Way Parity", out)
        self.assertIn("Corrupted GKE Rollout", out)
        self.assertIn("PSI Mix-Shift", out)

    def test_cli_json_and_sqlite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "cli.db"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(["audit", "--json", "--sqlite-out", str(db)])
            self.assertEqual(rc, 0)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["parity"]["referee_blame_accuracy_pct"], 100.0)
            self.assertTrue(db.exists())

    def test_cli_gate_modes(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc_fail = main(["audit", "--gate-mode", "registry_alias_only"])
            rc_pass = main(["audit", "--gate-mode", "sha256_readiness_gate"])
        self.assertEqual(rc_fail, 2)
        self.assertEqual(rc_pass, 0)

    def test_cli_bad_policy_returns_3(self) -> None:
        err = io.StringIO()
        with redirect_stderr(err):
            rc = main(["audit", "--policy", "/nonexistent/file.json"])
        self.assertEqual(rc, 3)
        self.assertIn("Policy error", err.getvalue())


if __name__ == "__main__":
    unittest.main()

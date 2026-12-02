"""SQLite parity and rollout attestation audit ledger with SQL views."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from mlops_serving_parity.attestation import RolloutSimulation
from mlops_serving_parity.parity import ParityAuditResult

SQL_DIR = Path(__file__).resolve().parents[2] / "sql"


def persist_audit_ledger(
    parity_res: ParityAuditResult,
    rollouts: list[RolloutSimulation],
    db_path: str | Path,
    *,
    run_id: str = "mlops-parity-run",
    seed: int = 42,
) -> Path:
    """Persist three-way parity checks and rollout attestation steps to SQLite."""
    target = Path(db_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target))
    try:
        conn.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        conn.executescript((SQL_DIR / "parity_views.sql").read_text(encoding="utf-8"))

        conn.execute("DELETE FROM feature_parity_checks WHERE run_id = ?", (run_id,))
        conn.execute("DELETE FROM rollout_attestations WHERE run_id = ?", (run_id,))
        conn.execute("DELETE FROM parity_audit_runs WHERE run_id = ?", (run_id,))

        conn.execute(
            """
            INSERT INTO parity_audit_runs (run_id, seed, num_entities, tolerance)
            VALUES (?, ?, ?, ?)
            """,
            (run_id, seed, parity_res.num_entities, parity_res.tolerance),
        )
        conn.executemany(
            """
            INSERT INTO feature_parity_checks (
                run_id, entity_id, spec_value, batch_value, serving_value, referee_verdict
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    run_id,
                    r.entity_id,
                    r.spec_value,
                    r.batch_value,
                    r.serving_value,
                    r.referee_verdict,
                )
                for r in parity_res.records
            ],
        )

        rollout_rows = []
        for sim in rollouts:
            for st in sim.steps:
                rollout_rows.append(
                    (
                        run_id,
                        sim.policy_mode,
                        st.step_idx,
                        st.served_requests,
                        st.unattested_requests,
                        st.blocked_pods,
                    )
                )
        conn.executemany(
            """
            INSERT INTO rollout_attestations (
                run_id, policy_mode, step_idx, served_requests,
                unattested_requests, blocked_pods
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            rollout_rows,
        )
        conn.commit()
    finally:
        conn.close()
    return target


def query_verdict_counts(db_path: str | Path, run_id: str) -> dict[str, int]:
    """Query referee verdict counts from SQL view v_parity_verdict_counts."""
    conn = sqlite3.connect(str(db_path))
    try:
        rows = conn.execute(
            """
            SELECT referee_verdict, entity_count
            FROM v_parity_verdict_counts
            WHERE run_id = ?
            """,
            (run_id,),
        ).fetchall()
        return {str(r[0]): int(r[1]) for r in rows}
    finally:
        conn.close()


def query_rollout_exposure(db_path: str | Path, run_id: str) -> list[dict[str, Any]]:
    """Query rollout exposure totals from SQL view v_rollout_exposure_summary."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT policy_mode, rollout_steps, total_served_requests,
                   total_unattested_requests, total_blocked_pods
            FROM v_rollout_exposure_summary
            WHERE run_id = ?
            ORDER BY policy_mode ASC
            """,
            (run_id,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

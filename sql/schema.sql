CREATE TABLE IF NOT EXISTS parity_audit_runs (
    run_id TEXT PRIMARY KEY,
    seed INTEGER NOT NULL,
    num_entities INTEGER NOT NULL,
    tolerance REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS feature_parity_checks (
    run_id TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    spec_value REAL NOT NULL,
    batch_value REAL NOT NULL,
    serving_value REAL NOT NULL,
    referee_verdict TEXT NOT NULL,
    PRIMARY KEY (run_id, entity_id)
);

CREATE TABLE IF NOT EXISTS rollout_attestations (
    run_id TEXT NOT NULL,
    policy_mode TEXT NOT NULL,
    step_idx INTEGER NOT NULL,
    served_requests INTEGER NOT NULL,
    unattested_requests INTEGER NOT NULL,
    blocked_pods INTEGER NOT NULL,
    PRIMARY KEY (run_id, policy_mode, step_idx)
);

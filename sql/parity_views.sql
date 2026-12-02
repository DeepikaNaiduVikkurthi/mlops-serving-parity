CREATE VIEW IF NOT EXISTS v_parity_verdict_counts AS
SELECT
    run_id,
    referee_verdict,
    COUNT(*) AS entity_count,
    ROUND(AVG(ABS(batch_value - serving_value)), 6) AS mean_two_way_abs_diff
FROM feature_parity_checks
GROUP BY run_id, referee_verdict;

CREATE VIEW IF NOT EXISTS v_rollout_exposure_summary AS
SELECT
    run_id,
    policy_mode,
    COUNT(*) AS rollout_steps,
    SUM(served_requests) AS total_served_requests,
    SUM(unattested_requests) AS total_unattested_requests,
    SUM(blocked_pods) AS total_blocked_pods
FROM rollout_attestations
GROUP BY run_id, policy_mode;

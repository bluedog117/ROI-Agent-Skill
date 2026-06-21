-- Reference SQL for the Skill ROI daily aggregate. The Python report module uses
-- the same null-preserving semantics so unknown values are not counted as false.
SELECT
  si.skill_name,
  si.skill_version,
  COALESCE(si.owner, 'NO_OWNER') AS owner,
  COUNT(*) AS call_count,
  AVG(CASE WHEN ar.task_success IS NULL THEN NULL WHEN ar.task_success = 1 THEN 1.0 ELSE 0.0 END) AS task_success_rate,
  AVG(CASE WHEN si.downstream_used IS NULL THEN NULL WHEN si.downstream_used = 1 THEN 1.0 ELSE 0.0 END) AS downstream_used_rate,
  AVG(CASE WHEN ar.human_override IS NULL THEN NULL WHEN ar.human_override = 1 THEN 1.0 ELSE 0.0 END) AS human_override_rate,
  AVG(CASE WHEN si.human_corrected IS NULL THEN NULL WHEN si.human_corrected = 1 THEN 1.0 ELSE 0.0 END) AS human_corrected_rate,
  COUNT(CASE WHEN ar.task_success IS NULL THEN 1 END) AS unknown_task_success_count,
  COUNT(CASE WHEN si.downstream_used IS NULL THEN 1 END) AS unknown_downstream_used_count,
  SUM(COALESCE(si.cost_usd, 0)) AS total_cost_usd,
  AVG(si.latency_ms) AS avg_latency_ms,
  COUNT(CASE WHEN si.failure_tag IS NOT NULL THEN 1 END) AS failure_count
FROM skill_invocations si
JOIN agent_runs ar ON ar.run_id = si.run_id
GROUP BY si.skill_name, si.skill_version, owner;

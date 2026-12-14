# Sensor policy integration draft

Owner: semcod/gitev. Candidate profile: policies/sensors.policy.
The profile uses the documented upstream Policy DSL syntax. No interpreter is
bundled and no policy is considered evaluated. The input packet contains facts
and a digest, not raw diagnostic logs or execution permission.

Validate using a trusted, independently pinned checkout:

    python "$POLICY_DSL_ROOT/tests/policy_dsl_check.py" validate policies/sensors.policy
    gitev-sensor-policy reports/sensors/diff.json --budget-available

The flags describe caller assertions, not proof or authorization. A production
adapter must verify the budget and qualified repair references independently.

## Standards adoption backlog

- docs: adopt published revision and policy digest, run prepare and final checker;
  canonical repository results belong to the owner, fleet reports to org/report.
- logs: pin a published contract, project URTLog events to it without rewriting
  historical bytes, validate with upstream logs_check.py. Keep raw logs private.
- report: wait for a published contract; do not claim adoption.
- policy-dsl: validate profile and implement domain evaluator using upstream IR;
  require independent effect authorization before dispatch.

This draft is not a validated wellmanifest/docs deliverable.

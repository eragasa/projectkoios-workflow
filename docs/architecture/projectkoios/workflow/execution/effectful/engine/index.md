# Effectful engine

## Responsibility

The `engine` boundary coordinates one durable effectful Workflow observation at
a time. It loads and replays the complete generic history, admits at most one
routing or successful effectful transition, and returns a closed technical
result distinct from the five owner outcome values.

`WorkflowEffectfulEngine` is the sole live coordinator in EEA-3. It uses the
EEA-2 scheduler, the canonical CPN firer, EEA-1 repository and host ports, and
the separate effectful replay boundary. It does not own operation credentials,
owner classification, reconciliation, cancellation, or domain evidence.

The implemented checkpoint is restricted to compiler plans admitted by
`WorkflowEffectfulPlan` and CPN transitions requiring no external output
assignment. The configured tests use a non-effecting in-memory host and do not
authorize a References host, synthetic owner effect, or production adoption.

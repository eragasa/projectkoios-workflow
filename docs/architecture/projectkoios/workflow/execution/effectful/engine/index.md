# Effectful engine

## Responsibility

The `engine` boundary coordinates one durable effectful Workflow observation at
a time. It loads and replays complete generic history, admits at most one
routing or successful effectful transition, and returns a closed technical
result distinct from the five owner outcome values.

`WorkflowEffectfulEngine` owns the live pre-start fence. Public owner entry is
possible only when the current call directly appends the intent link, owner
preparation reports `NEWLY_REGISTERED_PRISTINE`, and an immediately evaluated
`StartAuthorizationAdmitter` result is exactly `ADMITTED`. Missing, stale,
denied, substituted, exceptional, or indeterminate evidence returns waiting
with zero public starts. Restarted retained linkage never reuses an earlier
preparation or authorization observation as a start right.

`WorkflowEffectfulOutcomeAdmission` is the public owner-evidence append service.
It purely validates an already-retained owner outcome against the exact admitted
plan, compiler-owned binding, pending intent, occurrence, attempt, and owner
reference; constructs the complete `HistoryEvent`; and delegates only generic
compare-and-append plus exact-head readback. It performs no discovery,
classification, reconciliation, cancellation, owner invocation, or effect.

The boundary does not own operation credentials, owner journals, owner-state
classification, provider behavior, or application grant policy. Tests use
non-effecting local fakes and authorize no owner operation.

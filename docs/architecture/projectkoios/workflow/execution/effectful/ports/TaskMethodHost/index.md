# `TaskMethodHost` architecture

## Responsibility

`TaskMethodHost` is the nominal sole owner preparation and possible-entry
boundary for one exact compiler-emitted effectful implementation binding. Its
`implementation_binding` property identifies that plan binding, and its
`owner_record_loader` property supplies query-only retained-record access.

`prepare` durably retains or observes the exact SDK intent before possible owner
entry and returns `TaskMethodPreparationResult`: the exact `RetainedIntent` plus
a closed owner-journal disposition. `start(retained_intent=...)` performs at
most one owner-controlled entry or observation and returns a classified retained
outcome. Both operations receive an opaque correlation-only authorization
reference, but Workflow does not interpret credentials or mint authority.

Owner journals, entry-time state and authority checks, evidence, classification,
reconciliation, cancellation, and recovery remain owner responsibilities.

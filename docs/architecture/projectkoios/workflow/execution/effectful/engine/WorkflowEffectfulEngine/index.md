# `WorkflowEffectfulEngine`

## Responsibility

`WorkflowEffectfulEngine` is the closed nominal EEA-3 coordinator for one
admitted effectful run. Its constructor requires one `RunHistoryRepository`, one
`InputMaterializer`, and an exact host inventory covering compiler-owned
bindings by object identity.

`execute()` accepts the admitted plan, caller-owned run identity, exact initial
marking, explicit opaque attempt authorization, and transition bound. It returns
one `WorkflowEffectfulRunResult` after settlement, one committed transition, a
linked non-success pause, a wait for owner evidence, or a technical failure.

Only a direct new-append acknowledgement for the intent link grants the same
call permission to invoke `start`; idempotence or exact readback returns waiting.
The class is non-subclassable so invocation ordering cannot be replaced. It
does not expose reconciliation, cancellation, retry policy, a queue, a lease,
or a concrete persistence adapter.

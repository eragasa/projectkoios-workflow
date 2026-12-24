# `WorkflowEffectfulEngine`

## Responsibility

`WorkflowEffectfulEngine` is the closed nominal coordinator for one admitted
effectful run. Its constructor requires one `RunHistoryRepository`, one
`InputMaterializer`, one `StartAuthorizationAdmitter`, and an exact host
inventory covering compiler-owned bindings by object identity.

`execute()` accepts the admitted plan, caller-owned run identity, exact initial
marking, explicit correlation-only authorization reference, and transition
bound. It returns one `WorkflowEffectfulRunResult` after settlement, one
committed transition, a linked non-success pause, a wait for owner evidence, or
a technical failure.

Public owner entry requires three current-call facts: direct new intent-link
`APPENDED`, owner preparation `NEWLY_REGISTERED_PRISTINE`, and an immediately
evaluated exactly correlated application result `ADMITTED`. Every other family
returns without calling public `start`. The class is non-subclassable so this
ordering cannot be replaced.

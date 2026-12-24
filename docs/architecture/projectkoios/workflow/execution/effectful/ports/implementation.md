# `projectkoios.workflow.execution.effectful.ports` implementation

## Responsibility

All runtime interfaces inherit nominal `ABC`; `typing.Protocol` is not used.
Final public methods cannot be overridden and delegate to protected abstract
adapter hooks only after validating exact argument types and correlations.

`RunHistoryRepository` bounds loads, validates stream and repository identity,
and checks compare-and-append acknowledgement. `InputMaterializer` requires the
exact plan-owned binding object, verifies CPN definition and transition
correlation, and enforces descriptor role, metadata, count, and byte bounds.
`OwnerRecordLoader` validates exact opaque-reference readback without invoking
the owner.

`TaskMethodHost.prepare` validates the compiler binding, intent, authorization
correlation, and owner-loader boundary. Its adapter hook returns
`TaskMethodPreparationResult`, a frozen Mothership typed record containing the
exact `RetainedIntent` plus `TaskMethodPreparationDisposition`. The final method
rejects any retained-intent substitution. A disposition is durable owner
evidence, not authority to enter the effect.

`StartAuthorizationAdmitter.admit` is a distinct final template method. It
requires the exact plan-owned binding object and validates every result field
against its input tuple. The application adapter cannot replace the run,
binding, occurrence, attempt, intent content identity, owner intent reference,
or authorization reference. Only the closed `ADMITTED` kind may satisfy the
engine's last application-side fence; exceptions and uncertain application
state remain indeterminate.

`TaskMethodHost.start` remains the sole possible-entry seam. It validates the
retained intent and binding before the protected owner hook, then reuses the
existing pure outcome validator after return. Post-return validation is
correlation defense and never replaces owner classification or entry-time owner
authority checks.

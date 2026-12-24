# `projectkoios.workflow.execution.effectful.ports` architecture

## Responsibility

The `ports` module owns nominal runtime-enforced interfaces at the generic
history, input materialization, retained owner-record, owner-host, and final
application-authorization boundaries. Public template methods validate exact
Workflow invariants before and after delegating to concrete adapters.

`RunHistoryRepository` is the sole generic-history authority selected for a run.
`InputMaterializer` produces bounded owner-independent SDK payloads before an
attempt identity exists. `OwnerRecordLoader` reads exact retained owner records
without reconciliation or invocation. `TaskMethodHost.prepare` returns both the
exact retained intent and a closed owner disposition that distinguishes newly
registered pristine state from duplicate registration, prior claim, prior
entry, prior outcome, and indeterminate evidence.

`StartAuthorizationAdmitter` is a separate non-effecting final-admission port.
It evaluates current application authorization immediately before a possible
public `TaskMethodHost.start` call and returns only `ADMITTED`,
`NOT_ADMITTED_OR_STALE`, or `INDETERMINATE`. Its result correlates the exact run,
compiler-owned binding, occurrence, attempt, retained intent, owner reference,
and correlation-only `AuthorizationReference`.

Concrete adapters belong to application composition or the operation owner.
The module does not implement grants, owner-state classification, discovery,
reconciliation, cancellation, provider access, or effects.

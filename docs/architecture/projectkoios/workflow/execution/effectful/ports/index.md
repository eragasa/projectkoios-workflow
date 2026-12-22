# `projectkoios.workflow.execution.effectful.ports` architecture

## Responsibility

The `ports` module owns nominal runtime-enforced interfaces at the generic
history, input materialization, retained owner-record, and owner-host
boundaries. Public template methods validate exact Workflow invariants before
and after delegating to concrete adapters.

`RunHistoryRepository` is the sole generic history authority selected for a run.
`InputMaterializer` produces bounded owner-independent SDK payloads before an
attempt identity exists. `OwnerRecordLoader` reads exact retained owner records
without reconciliation or invocation. `TaskMethodHost` is the sole preparation and
possible-entry boundary for one exact compiler-produced effectful binding.

Concrete adapters belong to application composition or the operation owner;
none are implemented in EEA-1.

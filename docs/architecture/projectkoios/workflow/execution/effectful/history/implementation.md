# `projectkoios.workflow.execution.effectful.history` implementation

## Responsibility

Each event body and envelope is a frozen, slotted, keyword-only
`BaseTypedRecord`. `HistoryEvent` derives and validates its `EventKey` from the
stream key, sequence, predecessor, kind, and canonical body mapping.

`RunHistory` first validates stream ownership and predecessor linkage, then
folds semantic state. Routing and successful effectful commits advance marking
identity, revision, and transition count. Occurrence selection establishes one
durable occurrence reused by authorized attempts. Intent and outcome links
require exact occurrence, attempt, implementation, and retained-record
correlation.

Once the committed transition count equals the admitted limit, only a final
settlement event is accepted. Terminal classification must match the
reconstructed marking, revision, count, and admitted limit, and cannot hide a
pending occurrence.

Focused tests construct literal valid and corrupted streams. They do not invoke
a scheduler, repository backend, or operation owner.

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
correlation. EEA-3 derives the success-admission identity from the exact
compiler binding, occurrence, attempt, and owner-outcome identities and rejects
arbitrary placeholders during history construction and replay.

This validation is an intentional prerelease tightening of the version-1
in-memory history contract. EEA-1 and EEA-2 introduced no concrete durable
adapter or released compatibility promise; a retained stream containing an
arbitrary prior success-admission value is incompatible with EEA-3 rather than
silently accepted.

Once the committed transition count equals the admitted limit, only a final
settlement event is accepted. Terminal classification must match the
reconstructed marking, revision, count, and admitted limit, and cannot hide a
pending occurrence.

Focused tests construct literal valid and corrupted streams. They do not invoke
a scheduler, repository backend, or operation owner.

# Effectful replay

## Responsibility

The `replay` boundary validates one complete generic effectful history prefix
against the caller-supplied compiler plan, initial marking, deterministic CPN
semantics, and exact owner-retained records. It reconstructs current marking,
transition count, occurrence count, pending work, and settlement without
mutating history or invoking an owner.

Replay is separate from `WorkflowPureReplay`. It never fabricates a pure Task
step or treats an effectful result as a pure firing result. Owner records are
loaded only through query-only `OwnerRecordLoader` instances exposed by the
configured exact hosts.

Routing and linked success are refired through the canonical CPN firer. The
represented firing identity and successor marking must equal deterministic
reconstruction. Missing owner records remain unavailable evidence rather than
an inferred owner outcome.

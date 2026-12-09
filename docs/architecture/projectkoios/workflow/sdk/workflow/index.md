# `projectkoios.workflow.sdk.workflow` architecture

> **Status:** unreleased architecture candidate.

## Responsibility

`projectkoios.workflow.sdk.workflow` owns the `Workflow` source type. `Workflow`
is the sole nominal specialization of SDK `Task` and inherits the immutable
mini-net, method boundaries, parent-local child Task mapping, connections, and
exports.

Its distinct meaning is compilation boundary: the compiler produces a separate
execution plan for each nested `Workflow`. This is not a third
`TaskMethodRouteKind`; ordinary method boundaries inside the Workflow remain
`PURE` or `EFFECTFUL`.

A Workflow source object is immutable and non-executable. It contains no mutable
marking, scheduler, repository, worker, effect host, authority, or child-run
service. The Workflow library validates and compiles it into immutable plans and
supplies deterministic correlation/state-transition records. A consuming host
may persist or operate runs without transferring host ownership into the source
model.

The compiled plan CPN is flat. Ordinary child Task fragments may be namespaced
into that flat CPN, while a child `Workflow` remains a separate flat plan
connected through explicit typed bindings.

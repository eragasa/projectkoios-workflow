# `WorkflowEngine`

> **Status:** provisional library architecture. The existing pure-action chain is
> bounded implementation evidence; effectful compilation and outcome admission
> remain to be implemented.

## Responsibility

`WorkflowEngine` is the deterministic coordinator for one exact compiled plan,
selected CPN binding, and immutable runtime state. It branches first on the
closed `TaskMethodRouteKind` enum:

- `PURE` validates and admits one exact pure `Firer` result;
- `EFFECTFUL` constructs one immutable effectful intent and later admits one
  exact correlated outcome; and
- a child `Workflow` is coordinated through its separate plan and run boundary,
  not through the enum.

The engine library does not execute an effectful owner operation. It does not
own a dispatcher, persistence system, scheduler, worker process, provider
registry, or authority issuer. Those responsibilities belong to a consuming
host. The engine only produces or consumes the immutable records required for a
host-independent deterministic state transition.

For an effectful method, `SUCCEEDED` may reach CPN result admission. Rejected,
known-not-applied, failed-after-apply, ambiguous, stale, mismatched, or
unadmitted outcomes retain their exact meaning and cannot fabricate a success.
An ambiguous outcome blocks automatic redispatch.

Replay uses retained records and never invokes a pure owner unnecessarily or
repeats an effectful operation. Missing or corrupt required evidence fails
closed.

# `WorkflowExecutionPlan`

## Responsibility

`WorkflowExecutionPlan` is the immutable declaration of one compiled SDK
`Workflow`. It closes the Workflow content identity, canonical flat
`CpnDefinition`, execution profile, flattened Task occurrences, separately
compiled child-Workflow plan references, retained domain payload bindings,
compiler evidence, an exact canonical internal-routing transition inventory,
and method bindings partitioned by `TaskMethodRouteKind`. The compiler first
derives routing and one content identity for each source Task, method, path,
compiled transition, and route-kind association. It then retains exact pure
binding identities and effectful binding content identities in
`WorkflowCompiledCpnDefinition`. A separately versioned task-transition
provenance identity closes all four inventories. The enclosing plan repeats the
routing tuple and verifies the source Task routes and both binding inventories
exactly.

Pure bindings retain selected `Firer` descriptors and manifests. Effectful
bindings retain selected effectful-method implementation descriptors and
manifests. Both preserve exact Task content identity, method-boundary identity,
parent-local task path, and compiled transition association. The two binding
inventories are distinct so an effectful method can never be admitted to the
pure execution path. Internal routing names and both Task binding inventories
must form one non-overlapping complete partition of the compiled definition's
transitions. Removing, relabeling, or substituting a Task binding differs from
compiler provenance. Even coordinated changes to routing and binding identity
inventories cannot turn a transition into routing or move it between pure and
effectful categories while the source-derived Task-route inventory is retained.

The plan contains no live Task, callable, firer, host, provider, effect,
authority, repository, run, marking, scheduler, process handle, or owner-domain
payload body. An effectful binding is permission to construct a correlated
intent under separate runtime authority; it is not permission to execute the
effect.

A child `Workflow` plan remains a separate run target rather than another method
route kind. Deployment and host linking remain separate from semantic plan
identity. The additional provenance identity does not change the established
canonical-definition, execution-plan, or closure identity domains.

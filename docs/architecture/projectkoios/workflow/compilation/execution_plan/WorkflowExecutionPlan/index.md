# `WorkflowExecutionPlan`

## Responsibility

`WorkflowExecutionPlan` is the immutable declaration of one compiled SDK
`Workflow`. It closes the Workflow content identity, canonical flat
`CpnDefinition`, execution profile, flattened Task occurrences, separately
compiled child-Workflow plan references, retained domain payload bindings,
compiler evidence, and method bindings partitioned by `TaskMethodRouteKind`.

Pure bindings retain selected `Firer` descriptors and manifests. Effectful
bindings retain selected effectful-method implementation descriptors and
manifests. Both preserve exact Task content identity, method-boundary identity,
parent-local task path, and compiled transition association. The two binding
inventories are distinct so an effectful method can never be admitted to the
pure execution path.

The plan contains no live Task, callable, firer, host, provider, effect,
authority, repository, run, marking, scheduler, process handle, or owner-domain
payload body. An effectful binding is permission to construct a correlated
intent under separate runtime authority; it is not permission to execute the
effect.

A child `Workflow` plan remains a separate run target rather than another method
route kind. Deployment and host linking remain separate from semantic plan
identity.

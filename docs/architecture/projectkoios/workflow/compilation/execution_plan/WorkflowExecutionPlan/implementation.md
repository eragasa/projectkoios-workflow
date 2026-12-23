# `WorkflowExecutionPlan` implementation

## Responsibility

Use one frozen, slotted aggregate with bounded canonically ordered tuples and
standard `projectkoios.serialization` mappings. Validate that every reachable
non-opaque Task method occurs in exactly one route-specific binding inventory.

The compiler derives canonical routing names from source Task boundaries before
constructing implementation bindings. It also derives a versioned Task-route
identity from each source Task identity, method-boundary identity, occurrence
path, compiled transition, and declared route kind. After binding construction,
the compiled CPN record retains the exact pure binding identities and exact
effectful binding content identities beside the routing and Task-route
inventories. A separately versioned `task_transition_provenance_identity` closes
those inventories without
silently changing the established canonical-CPN or execution-plan identity
domains. The enclosing plan repeats the routing tuple and rejects any difference
from the source-derived Task-route inventory or either compiler binding
inventory.

Routing, pure, and effectful categories must be unique, non-overlapping, and an
exact cover of the definition's transitions. Each binding owns its canonical
content identity and validates the exact Task identity, method boundary, task
path, transition name, selected descriptor, manifest, and contract version.
Changing an effectful implementation descriptor, implementation revision,
manifest, boundary, path, or transition changes the existing plan identity and
also differs from the compiler-retained binding inventory. Changing a host,
worker location, lease, scheduling choice, or runtime authority does not change
the semantic plan and belongs to later execution linkage.

The plan contains the current Workflow's flat CPN only. Child Workflow plan
identities are closed references; child markings, histories, and graph bodies
are not copied into the parent. Direct and indirect plan cycles are rejected.

Complete conformance proves that equivalent immutable source and selections
produce equal canonical plans, missing or substituted route bindings fail
closed, and effectful plan construction performs no effect. Literal pure-plan
vectors preserve the pre-EEA-2 canonical-definition, execution-plan, and closure
identities for unchanged source, selections, and profile values; new route
provenance occupies its own versioned identity domain.

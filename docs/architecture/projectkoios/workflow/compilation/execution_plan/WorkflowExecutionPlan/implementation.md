# `WorkflowExecutionPlan` implementation

## Responsibility

Use one frozen, slotted aggregate with bounded canonically ordered tuples and
standard `projectkoios.serialization` mappings. Validate that every reachable
non-opaque Task method occurs in exactly one route-specific binding inventory.

The target plan fields include separate tuples for pure method implementation
bindings and effectful method implementation bindings. Each binding owns its
canonical content-identity string and validates the exact Task identity, method
boundary, task path, transition name, selected descriptor, manifest, and
contract version. No family of one-field operation, implementation, occurrence,
attempt, or content-identity wrapper classes is required for this feature.

Plan content identity covers the ordered identities of both binding inventories.
Changing an effectful implementation descriptor, implementation revision name,
manifest, boundary, path, or transition changes the plan. Changing a host,
worker location, lease, scheduling choice, or runtime authority does not change
the semantic plan and belongs to later execution linkage.

The plan contains the current Workflow's flat CPN only. Child Workflow plan
identities are closed references; child markings, histories, and graph bodies
are not copied into the parent. Direct and indirect plan cycles are rejected.

Complete conformance proves that equivalent immutable source and selections
produce equal canonical plans, missing or substituted route bindings fail
closed, effectful plan construction performs no effect, and pure-only plan bytes
remain unchanged when the effectful inventory is empty.

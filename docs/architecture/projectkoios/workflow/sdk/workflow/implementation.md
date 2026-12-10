# `projectkoios.workflow.sdk.workflow` implementation

## Responsibility

Implement `Workflow` as the sole nominal SDK Task specialization rather than a
parallel root or executable service object. Its immutable state is inherited
Mothership Task metadata plus the SDK CPN fragment, constructor boundary, method
boundaries, parent-local child mapping, connections, and exports.

Validation rejects unresolved child inputs, duplicate local names, namespace
collisions, ambiguous exports, undeclared exits, recursive containment, and
source cycles. Direct composition requires exact contracts and CPN colors;
differences require explicit adapter Tasks.

Compilation owns deterministic namespace qualification, fragment composition,
canonical flat-definition production, route-aware pure/effectful method binding,
child-plan binding construction, and plan identity. It imports no owner methods
and invokes no implementation.

A nested `Workflow` produces a separate child-plan declaration. Immutable child
intent, observation, relation, and terminal-delivery records may correlate a
host-operated child run, but the SDK does not require Workflow-owned persistence,
dispatch, scheduling, or authority services.

# `projectkoios.workflow.sdk.workflow` implementation

## Responsibility

Implement `Workflow` as the sole nominal SDK Task specialization rather than as a parallel root or executable service object. Its immutable definition uses the inherited Mothership Task fields, CPN fragment, child Task mapping, constructor boundary, method boundaries, connections, and exports. It adds only the nominal meaning required to identify a separately compiled and persisted Workflow execution boundary.

Validation must reject missing child inputs, duplicate local identities, namespace collisions, ambiguous exports, undeclared exits, recursive Workflow containment, and cycles in the source dependency graph. Canonical ordering must be explicit. Direct connections require exact semantic contracts and CPN colors; mismatches require explicit adapter Tasks. No compiler behavior may depend on owner dictionary ordering, module imports, class discovery, mutable globals, or arbitrary callables.

Compilation owns namespace assignment verification, CPN fragment composition, canonical flat-definition production, initial-marking construction, execution-profile closure, child-plan binding construction, and final execution-plan identity. The SDK Workflow definition does not retain service-side compiler objects or live CPN engine state.

A Workflow may be used in a parent Task position. That use creates a child-plan declaration and, at runtime, a separately persisted child Workflow run. The parent retains typed request, relation, observation, and terminal-delivery records rather than a Python reference to the child Workflow object.

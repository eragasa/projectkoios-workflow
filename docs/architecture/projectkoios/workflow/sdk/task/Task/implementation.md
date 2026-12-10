# `projectkoios.workflow.sdk.task.Task` implementation

## Responsibility

Implement `Task` as a frozen, slotted nominal subclass of the exact Mothership `Task` type. Preserve inherited validation and serialization rather than redeclaring Mothership-owned semantics.

The constructor accepts complete immutable authoring state. It copies and canonicalizes the child mapping, requires SDK `Task` hierarchy membership for child values, rejects invalid names, excessive depth, and cycles, and validates that every boundary, connection, and export references an existing fragment port in the correct structural scope.

Direct composition uses an exact-only rule. Control connects only to control. Payload connects only when the complete payload contracts are equal. Connected ports must use the same exact CPN color name and color definition. Any difference requires an explicit adapter Task; the compiler performs no coercion, schema subtyping, media conversion, or size-based port compatibility.

A retained domain-payload reference is a value binding rather than a port connection. Its schema and media type must equal the target payload declaration and its byte size must not exceed the declared maximum. It cannot bind a control port.

Task content identity hashes the standard canonical serialization of inherited Mothership state and all Workflow-owned fragment, boundary, child, connection, and export state. Boundary identities do not include the enclosing Task identity.

`Workflow` is the only permitted SDK subclass. Owners create ordinary `Task` or `Workflow` values rather than adding owner subclasses. Python pickle is not a contract, and no runtime callable, engine, provider, mutable marking, or live payload object may be retained by Task source state.

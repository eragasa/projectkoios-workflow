# `TaskMethodBoundary` implementation

## Responsibility

`TaskMethodBoundary` is a frozen, slotted typed record containing:

- `method_name`;
- canonically ordered `TaskArgumentPort` records;
- one request-port identity;
- one exact `CpnTransitionName` owned by the Task fragment;
- one `TaskResultPort` with a payload or unit result contract;
- canonically ordered `TaskErrorPort` alternatives;
- `TaskRouteKind.PURE` or `TaskRouteKind.EFFECTFUL`;
- `contract_version`;
- a content-derived `TaskMethodBoundaryIdentity`.

Argument ordinals must be contiguous from zero. Roles, declared error identities, and request, argument, success, and error port names must not overlap. Request and argument ports must reference fragment entry ports. Success and error ports must reference fragment exit ports. The transition name must resolve to exactly one transition in the same fragment.

The route kind is declarative. Pure routes may be lowered only to deterministic effect-free execution. Effectful routes require a durable request/outcome implementation outside the pure `Firer`. The boundary record does not prescribe a shared runtime lifecycle.

Compilation consumes the immutable declaration. It must not import, inspect, persist, or invoke a Python method body. Payload compatibility between connected ports is not inferred by this record.

# `TaskMethodBoundary` implementation

## Responsibility

The public enum is `TaskMethodRouteKind`, with exactly `PURE` and `EFFECTFUL`.
The name is scoped to method boundaries and has no compatibility alias because
no artifact or external adoption was designated under the obsolete unreleased
name.

`TaskMethodBoundary` is a frozen, slotted typed record containing:

- one `TaskMethodRouteKind` value;
- `method_name`;
- canonically ordered `TaskArgumentPort` records;
- one request-port name;
- one exact `CpnTransitionName` owned by the Task fragment;
- one `TaskResultPort` with a payload or unit result contract;
- canonically ordered `TaskErrorPort` alternatives;
- `contract_version`; and
- one content-derived boundary identity under the existing Task identity model.

Argument ordinals are contiguous from zero. Roles, error codes, and request,
argument, success, and error port names do not overlap. All declared ports and
the transition resolve exactly within the same `CpnFragment`.

The compiler branches on the enum before inspecting implementation selections.
A pure method requires exactly one compatible pure `Firer` selection. An
effectful method requires exactly one compatible effectful-method implementation
selection and must not accept a `Firer`. Missing, duplicate, substituted, extra,
or cross-kind selections fail closed.

The boundary does not contain a Python method, callable, implementation name,
host, authority, invocation, attempt, effect outcome, or child connection.
Payload compatibility between connected ports remains explicit composition
validation rather than signature inference.

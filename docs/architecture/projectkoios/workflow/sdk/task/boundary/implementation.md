# `projectkoios.workflow.sdk.task.boundary` implementation

## Responsibility

The package defines frozen, slotted typed records:

- `TaskConstructorBoundary`;
- `TaskMethodBoundary`;
- `TaskArgumentPort`;
- `TaskResultPort`;
- `TaskErrorPort`;
- the closed result, error, and route-kind contracts used by those records.

Each record calls `super().__post_init__()` for Mothership-owned field validation and then validates its own correlated state. Public `from_mapping()` reconstructs wire values and delegates semantic validation to the constructor. Serialization uses `projectkoios.serialization`; no private codec, registry, callable discovery, or compatibility alias is permitted.

Argument ports contain an explicit role, zero-based ordinal, payload contract, and fragment-port identity. The current record does not represent defaults, omitted arguments, positional-only parameters, keyword-only parameters, `*args`, or `**kwargs`. An authoring adapter must reject unsupported signature shapes rather than infer missing semantics.

A method result always names one terminal success port. `TaskPayloadResultContract` declares a payload result. `TaskUnitResultContract` declares successful completion without a domain payload. Declared errors are a canonically ordered closed union of stable error identities and payload contracts. Raw exception classes and traceback text are not domain contracts.

The target `TaskMethodRouteKind.PURE` and `TaskMethodRouteKind.EFFECTFUL` values are static closed declarations. Pure execution remains deterministic and effect-free. Effectful execution uses immutable descriptor, intent, outcome, and replay contracts and must never execute through the pure `Firer`. Effect execution, persistence, scheduling, and authority remain host-owned.

Boundary validation requires referenced ports and method transitions to exist in the same fragment. Parent-local composition applies the separately accepted exact-only rule: equal semantic kind, equal payload contract when payload-bearing, and equal CPN color name and definition. Any mismatch requires an explicit adapter Task.

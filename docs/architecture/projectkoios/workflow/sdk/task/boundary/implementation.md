# `projectkoios.workflow.sdk.task.boundary` implementation

## Responsibility

The package defines frozen, slotted typed records:

- `TaskConstructorBoundary`;
- `TaskMethodBoundary`;
- `TaskArgumentPort`;
- `TaskResultPort`;
- `TaskErrorPort`;
- the closed result, error, and route-kind contracts used by those records.

Each record validates its own closed state in `__post_init__`. `_from_mapping` reconstructs wire values and delegates semantic validation to the constructor. Serialization uses `projectkoios.serialization`; no private codec, registry, callable discovery, or compatibility alias is permitted.

Argument ports contain an explicit role, zero-based ordinal, payload contract, and fragment-port identity. The current record does not represent defaults, omitted arguments, positional-only parameters, keyword-only parameters, `*args`, or `**kwargs`. An authoring adapter must reject unsupported signature shapes rather than infer missing semantics.

A method result always names one terminal success port. `TaskPayloadResultContract` declares a payload result. `TaskUnitResultContract` declares successful completion without a domain payload. Declared errors are a canonically ordered closed union of stable error identities and payload contracts. Raw exception classes and traceback text are not domain contracts.

`TaskRouteKind.PURE` and `TaskRouteKind.EFFECTFUL` are static declarations. They do not define a shared in-flight lifecycle. Pure execution remains deterministic and effect-free. Effectful execution requires the separately reviewed durable effect lifecycle and must not execute through the pure `Firer`.

Boundary validation requires referenced ports and method transitions to exist in the same fragment. Parent-local composition applies the separately accepted exact-only rule: equal semantic kind, equal payload contract when payload-bearing, and equal CPN color name and definition. Any mismatch requires an explicit adapter Task.

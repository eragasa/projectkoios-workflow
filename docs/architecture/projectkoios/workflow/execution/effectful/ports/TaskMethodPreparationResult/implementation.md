# `TaskMethodPreparationResult` implementation

## Responsibility

The implementation is a frozen, slotted, keyword-only Mothership
`BaseTypedRecord`. `from_mapping` accepts exactly `retained_intent` and
`disposition`, reconstructs `RetainedIntent` through its owning record method,
and decodes the closed enum by exact wire value. Unknown fields, missing fields,
wrong nominal values, and unknown dispositions fail closed.

`TaskMethodHost.prepare` validates that the returned retained intent equals the
exact request before exposing the result to the engine. The engine records the
disposition only as a current observation; it never reconstructs owner state
from opaque references or exceptions and never treats preparation as a grant.

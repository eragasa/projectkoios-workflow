# `projectkoios.workflow.execution.effectful.ports` implementation

## Responsibility

All runtime interfaces inherit nominal `ABC`; `typing.Protocol` is not used.
Final public methods cannot be overridden and delegate to protected abstract
adapter hooks only after validating exact argument types and correlations.

`RunHistoryRepository` bounds loads, validates stream and repository identity, and
checks compare-and-append acknowledgement. `InputMaterializer` requires the
exact plan-owned binding object, verifies CPN definition/transition correlation,
and enforces descriptor role, metadata, count, and byte bounds.

`OwnerRecordLoader` validates exact opaque-reference readback without invoking the
owner. `TaskMethodHost.prepare` validates binding and loader boundaries before owner
retention. `TaskMethodHost.start` checks the retained intent binding before the
sole
possible-entry hook, then reuses the existing pure outcome validator after
return. Post-return validation is correlation defense and does not replace
owner classification.

Focused test doubles count delegate calls to prove substitution and foreign
binding failures occur before materialization or possible owner entry.

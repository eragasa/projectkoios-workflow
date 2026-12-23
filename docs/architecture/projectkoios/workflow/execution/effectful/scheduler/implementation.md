# `effectful.scheduler` implementation

## Responsibility

`WorkflowEffectfulScheduler.execute()` requires an exact admitted plan and exact
immutable marking. It obtains one already-classified common observation from
`WorkflowSequentialSchedulingKernel` and maps that observation to immutable
route-specific decision records. Common enablement, selection, failure, empty,
and compiler-route policy is not repeated in this wrapper.

A settled observation yields `WorkflowEffectfulSettledDecision`; a selected
compiler routing transition yields `WorkflowEffectfulRoutingDecision`; a
selected effectful Task route yields `WorkflowEffectfulTaskDecision`; common or
unsupported-route failure yields `WorkflowEffectfulSchedulingFailed` with a
stable structural code.
Each record validates evidence correlation and selected-transition equality.

The scheduler is closed to subclassing and contains no mutable scheduling state.

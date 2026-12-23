# `WorkflowEffectfulScheduler` architecture

## Responsibility

`WorkflowEffectfulScheduler` is the public effectful-only one-observation
classifier. It consumes `WorkflowEffectfulPlan` and `CpnMarking` and returns one
closed immutable scheduling decision while leaving the marking unchanged.

It is not a run engine, dispatcher, coordinator, retry policy, history writer,
or owner adapter. Its only scheduling authority is the shared private kernel;
its own responsibility is route-specific classification against the admitted
binding index.

# `projectkoios.workflow.execution` implementation

## Responsibility

The source package is split into `pure` and `effectful` subpackages. Pure
classes remain pure-only. EEA-1 adds the effectful subpackage without changing
pure execution or introducing live mixed-route coordination.

```text
src/python/projectkoios/workflow/execution/
  pure/        # existing pure plan, scheduler, executor, records, replay
  effectful/   # deterministic keys, generic history, nominal ports
```

`WorkflowCompiler` in `projectkoios.workflow.compilation` is the only plan and
implementation-binding producer. Execution code consumes those immutable
values. Canonical CPN values remain in `projectkoios.petrinet.cpn`; execution
must not duplicate marking state or infer scheduling from retained history.

## Current maturity

The pure boundary is implemented separately. The effectful boundary currently
implements EEA-1 only: identity derivation, history records and validation via
inherited Mothership serialization, and nominal ABC ports. It does not
implement a
live effectful scheduler, concrete generic-history storage, owner invocation,
reconciliation, cancellation, or deployment composition.

## Evidence mapping

- `tests/projectkoios/workflow/execution/pure/` verifies the pure boundary.
- `tests/projectkoios/workflow/execution/effectful/` verifies EEA-1 records,
  identities, history, and ports.
- `tests/projectkoios/workflow/architecture/test__EffectfulExecutionEea1.py`
  verifies dependency, ownership, documentation, and package boundaries.
- `python/tests/projectkoios/petrinet/cpn/binding/test__BindingState.py`
  verifies canonical CPN binding-state representation.

Later EEA checkpoints require separate implementation and integration review.

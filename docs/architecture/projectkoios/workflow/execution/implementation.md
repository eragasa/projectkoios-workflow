# `projectkoios.workflow.execution` implementation

## Responsibility

The source package contains route-specific `pure` and `effectful` subpackages
plus one private `_scheduling.py` kernel. Pure classes remain pure-only. EEA-2
preserves their public behavior while moving canonical CPN enablement,
selection, common outcome classification, and compiler-route classification
behind the shared kernel. The development coordinator consumes the same kernel.

```text
src/python/projectkoios/workflow/execution/
  _scheduling.py  # sole canonical observation and route-classification authority
  pure/           # pure plan, decision mapping, executor, records, replay
  effectful/      # keys, history, plan, decision mapping, nominal ports
```

`WorkflowCompiler` in `projectkoios.workflow.compilation` is the only plan and
implementation-binding producer. Execution code consumes those immutable
values. Canonical CPN values remain in `projectkoios.petrinet.cpn`; execution
must not duplicate marking state or infer scheduling from retained history.

## Current maturity

The effectful boundary currently implements EEA-2: the EEA-1 identity/history
foundation plus exact effectful-only plan admission and one-observation
decision mapping. Admission validates complete installed-profile compatibility
and exact compiler route coverage. It rejects pure and child bindings. It does not
implement a live run engine, CPN advancement, concrete generic-history storage,
owner invocation, reconciliation, cancellation, or deployment composition.

## Evidence mapping

- `tests/projectkoios/workflow/execution/pure/` verifies the pure boundary.
- `tests/projectkoios/workflow/execution/effectful/` verifies EEA-1 records and
  ports plus EEA-2 plan admission and scheduling classification.
- `tests/projectkoios/workflow/architecture/test__EffectfulExecutionEea2.py`
  verifies dependency, kernel ownership, documentation, and package boundaries.
- `python/tests/projectkoios/petrinet/cpn/binding/test__BindingState.py`
  verifies canonical CPN binding-state representation.

Later EEA checkpoints require separate implementation and integration review.

# `projectkoios.workflow.execution` implementation

## Responsibility

The source package contains route-specific `pure` and `effectful` subpackages
plus one private `_scheduling.py` kernel. Pure classes remain pure-only. EEA-3
preserves their public behavior while using the EEA-2 canonical CPN enablement,
selection, common outcome classification, and compiler-route classification
kernel for effectful replay and live coordination. The development coordinator
continues to consume the same kernel.

```text
src/python/projectkoios/workflow/execution/
  _scheduling.py  # sole canonical observation and route-classification authority
  pure/           # pure plan, decision mapping, executor, records, replay
  effectful/      # keys, history, plan, scheduler, replay, bounded engine, ports
```

`WorkflowCompiler` in `projectkoios.workflow.compilation` is the only plan and
implementation-binding producer. Execution code consumes those immutable
values. Canonical CPN values remain in `projectkoios.petrinet.cpn`; execution
must not duplicate marking state or infer scheduling from retained history.

## Current maturity

The effectful boundary currently implements EEA-3: the EEA-1 identity/history
foundation, EEA-2 exact effectful-only plan admission and scheduling, plus pure
retained replay and bounded one-transition coordination. Admission validates
complete installed-profile compatibility and exact compiler route coverage. It
rejects pure and child bindings. EEA-3 still does not implement concrete
generic-history storage, an operation-owner adapter, reconciliation,
cancellation, worker scheduling, or deployment composition.

## Evidence mapping

- `tests/projectkoios/workflow/execution/pure/` verifies the pure boundary.
- `tests/projectkoios/workflow/execution/effectful/` verifies EEA-1 records and
  ports, EEA-2 plan/scheduling, and EEA-3 replay/engine behavior.
- `tests/projectkoios/workflow/architecture/test__EffectfulExecutionEea3.py`
  verifies engine/replay documentation, exports, and policy boundaries.
- `python/tests/projectkoios/petrinet/cpn/binding/test__BindingState.py`
  verifies canonical CPN binding-state representation.

Later EEA checkpoints require separate implementation and integration review.

# `projectkoios.workflow.execution.effectful` implementation

## Responsibility

The package contains exactly four modules: `__init__.py`, `keys.py`,
`history.py`, and `ports.py`. It deliberately contains no helper
module, identity factory service, persistence adapter, scheduler, or owner
implementation.

All durable records inherit Mothership `BaseTypedRecord`, call the parent
validation once, expose public `from_mapping`, and rely on final core
`to_json`/`from_json`. Identity preimages use
`TypedJsonMappingSerializer`. New records use frozen, slotted, keyword-only
dataclasses.

`BindingState` is imported from the canonical CPN package rather than copied
into Workflow. `WorkflowCompiler` remains the sole plan/binding producer, and
`InputMaterializer` requires object identity membership in the admitted plan to
reject reconstructed substitutions. The `ports` module exposes the nominal
`RunHistoryRepository`, `InputMaterializer`, `OwnerRecordLoader`, and `TaskMethodHost` boundaries.

`RunHistory` validates predecessor linkage, event ordering, marking revisions,
occurrence/attempt derivation, success correlation, transition counts, and
settlement. The fold carries only validation state and performs no scheduling
or owner I/O.

`HistoryEvent` and `RunHistory` use the inherited final Mothership
`to_json()`/`from_json()` boundary directly. Concrete repository or transport
adapters own any pre-parse byte limits required by their resource boundary;
Workflow does not duplicate the core codec or impose a universal wire policy.

## Evidence mapping

- `test__runtime_key_contract.py`: literal independent identity preimages.
- `test__RunHistory.py`: serialization, ordering, correlation, exact-limit,
  occurrence reuse, and failure-family behavior.
- `test__effectful_ports.py`: nominal ports, substitution rejection, repository
  correlation, and pre-entry host fences.
- `test__EffectfulExecutionEea1.py`: package and policy architecture checks.

This implementation is prerelease EEA-1 evidence and authorizes no effect.

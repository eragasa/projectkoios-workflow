# `projectkoios.workflow.execution.effectful` architecture

## Responsibility

`projectkoios.workflow.execution.effectful` owns the EEA-1 Workflow semantics
needed before any live effectful engine exists: deterministic semantic keys,
compact append-only run history, standard Mothership record serialization, and
nominal ports for application and owner composition.

The package keeps selection, compiler binding, occurrence, request commitment,
attempt, event, owner record, and repository authority as separate concepts.
Occurrence and attempt identities are derived from explicit canonical
preimages. They are correlation values and never grant authority to invoke an
operation owner.

Generic history retains compact identities, input witnesses, outcome kinds, and
opaque references. It excludes owner payload bytes, credentials, provider
resources, filesystem paths, capabilities, mutable plans, and owner journals.
History validation is pure retained-record replay; it does not schedule, refire,
query, reconcile, or invoke an owner.

## Module boundaries

- [`keys`](keys/) owns semantic key and witness derivation.
- [`history`](history/) owns closed event records and complete-history folds.
  Its records use inherited Mothership `to_json()` and `from_json()` methods.
- [`ports`](ports/) owns nominal repository, materializer, loader, and host
  boundaries.

## Exclusions

EEA-1 contains no concrete repository, worker, queue, lease, scheduler, owner
adapter, retry loop, or effect implementation. Pure execution remains in
`projectkoios.workflow.execution.pure`.

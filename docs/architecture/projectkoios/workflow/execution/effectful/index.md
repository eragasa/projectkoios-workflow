# `projectkoios.workflow.execution.effectful` architecture

## Responsibility

`projectkoios.workflow.execution.effectful` owns the EEA-1 identity/history
foundation and EEA-2 effectful-only plan and scheduling semantics. It provides
deterministic keys, compact append-only history, standard Mothership record
serialization, exact plan admission, one-observation route classification, and
nominal ports for later application and owner composition.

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
- [`plan`](plan/) owns exact effectful-only compiler-plan admission.
- [`ports`](ports/) owns nominal repository, materializer, loader, and host
  boundaries.
- [`scheduler`](scheduler/) classifies shared-kernel observations without firing
  or owner entry.

## Exclusions

EEA-2 contains no concrete repository, worker, queue, lease, run engine, owner
adapter, retry loop, CPN advancement, or effect implementation. Pure execution
remains in `projectkoios.workflow.execution.pure` and keeps its public plan,
scheduler, executor, and replay boundaries.

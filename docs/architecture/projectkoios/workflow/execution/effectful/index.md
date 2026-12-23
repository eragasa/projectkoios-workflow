# `projectkoios.workflow.execution.effectful` architecture

## Responsibility

`projectkoios.workflow.execution.effectful` owns the EEA-1 identity/history
foundation, EEA-2 effectful-only plan and scheduling semantics, and the EEA-3
bounded engine/replay checkpoint. It provides deterministic keys, compact
append-only history, standard Mothership record serialization, exact plan
admission, canonical CPN observation and firing, pure retained replay, and a
possible-entry host fence.

The package keeps selection, compiler binding, occurrence, request commitment,
attempt, event, owner record, and repository authority as separate concepts.
Occurrence and attempt identities are derived from explicit canonical
preimages. They are correlation values and never grant authority to invoke an
operation owner.

Generic history retains compact identities, input witnesses, outcome kinds, and
opaque references. It excludes owner payload bytes, credentials, provider
resources, filesystem paths, capabilities, mutable plans, and owner journals.
`RunHistory` structural validation remains I/O-free. `WorkflowEffectfulReplay`
adds plan-aware pure validation, deterministic scheduling/refiring, and exact
query-only owner-record loading; it never prepares, starts, reconciles, or
mutates an owner.

## Module boundaries

- [`keys`](keys/) owns semantic key and witness derivation.
- [`history`](history/) owns closed event records and complete-history folds.
  Its records use inherited Mothership `to_json()` and `from_json()` methods.
- [`plan`](plan/) owns exact effectful-only compiler-plan admission.
- [`ports`](ports/) owns nominal repository, materializer, loader, and host
  boundaries.
- [`scheduler`](scheduler/) classifies shared-kernel observations without firing
  or owner entry.
- [`replay`](replay/) validates retained plan, owner-link, firing, and settlement
  evidence without owner invocation or mutation.
- [`engine`](engine/) coordinates one bounded live transition behind the intent
  linkage and restart fences.

## Exclusions

EEA-3 contains no concrete repository, worker fleet, queue, lease, owner
adapter, reconciliation loop, cancellation system, or effect implementation.
It does not integrate a References owner or synthetic effect. Pure execution
remains in `projectkoios.workflow.execution.pure` and keeps its public plan,
scheduler, executor, and replay boundaries.

# `projectkoios.workflow.execution.effectful` architecture

## Responsibility

`projectkoios.workflow.execution.effectful` owns the EEA-1 identity/history
foundation, EEA-2 effectful-only plan and scheduling semantics, EEA-3 bounded
execution/replay, and the Workflow-owned EEA-4 admission fences required before
an application may compose an operation owner.

The package provides deterministic runtime keys, compact append-only history,
Mothership record serialization, exact compiler-plan admission, canonical CPN
observation and firing, pure retained replay, nominal owner preparation,
non-effecting final application authorization, and public complete-history-event
outcome admission. `WorkflowCompiler` remains the only plan and implementation
binding producer, while the CPN marking remains the only scheduling truth.

Public owner entry requires three current-call facts: a directly `APPENDED`
generic intent link, `NEWLY_REGISTERED_PRISTINE` owner preparation, and an
immediately evaluated `ADMITTED` authorization result. None is inferred from an
opaque reference, exception, restart, prior grant, or equal reconstructed
binding. The owner still rechecks its own durable state and authority at actual
entry.

Generic history retains compact identities, witnesses, outcome kinds, and opaque
references. It excludes payload bodies, credentials, capabilities, mutable
plans, provider resources, filesystem paths, and owner journals.
`WorkflowEffectfulOutcomeAdmission` may append an already-retained outcome only
after pure exact correlation validation; it never discovers, classifies,
reconciles, cancels, or invokes the owner.

## Module boundaries

- [`keys`](keys/) owns semantic key and witness derivation.
- [`history`](history/) owns closed events and complete-history folds.
- [`plan`](plan/) owns exact effectful-only compiler-plan admission.
- [`ports`](ports/) owns nominal repository, materializer, retained-record,
  preparation, host-entry, and authorization-admission boundaries.
- [`scheduler`](scheduler/) classifies shared-kernel observations without owner
  entry.
- [`replay`](replay/) performs query-only validation and deterministic refiring.
- [`engine`](engine/) owns live execution, the three-part pre-start fence, and
  public retained-outcome event admission.

## Exclusions

This slice contains no concrete application adapter, owner adapter, queue,
lease, discovery service, reconciliation loop, cancellation system, provider,
storage mutation, or effect. It authorizes no References operation, synthetic
PDF bytes, release, deployment, or adoption.

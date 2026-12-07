# Make complex CPN records keyword-only

- **Task identity:** `20261207d-keyword-only-complex-records`
- **Status:** queued after `20261207c-directional-snakes-collaborator-names`
- **Owner:** `projectkoios-workflow`
- **Scope:** complex immutable records in `projectkoios.petrinet.cpn`

## Problem

Several records accept long positional constructor sequences containing adjacent values with similar nominal types. This makes call sites difficult to review and allows ordering mistakes that are detected only after construction or validation.

## Required outcome

Use keyword-only construction for complex records, including at least:

- `CpnDefinition`;
- `CpnTransitionDefinition`;
- `CpnArcDefinition`;
- `CpnEnablementResult`;
- `CpnSelectionResult`;
- `CpnFiringInput`; and
- `CpnFiringResult`.

Keep concise scalar wrappers, identifiers, names, content identities, versions, and small unambiguous value objects positional unless evidence shows a concrete ambiguity.

Update every production caller and maintained test directly. Add no positional compatibility shim or alternate constructor that recreates the same ambiguity.

## Preservation boundary

Constructor syntax may change, but canonical bytes, identity preimages, validation, ordering, equality, and semantic results must remain unchanged. Frozen SDK constructors are outside scope.

## Validation

- constructor signature and wrong-order regression tests;
- canonical-vector and content-identity parity;
- full Workflow and SDK suites;
- Ruff, mypy, build, clean-wheel tests, and `git diff --check`.

## Closure condition

Complex call sites name every field explicitly, while simple nominal scalar construction remains concise.

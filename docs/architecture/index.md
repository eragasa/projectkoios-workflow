# Architecture documentation

## Responsibility

This tree records the architecture present in the current
`projectkoios-workflow` Git tree. It mirrors Python ownership from
`projectkoios` through packages, modules, and architecture-significant public
classes. It distinguishes implemented evidence, explicit exclusions,
unresolved design, and future gates; it does not record task status or authorize
an external effect.

The executable process formalism is an immutable compiled colored Petri net
(CPN). The canonical CPN package owns definitions, markings, bindings,
selection, and firing semantics. Workflow compilation owns accepted-plan
closure. Pure execution remains pure-only. The private execution scheduling
kernel is the sole Workflow importer of CPN enablement and selection. The
[effectful boundary](projectkoios/workflow/execution/effectful/index.md) owns
exact plan admission, deterministic identities, compact history, bounded
one-transition execution, and pure retained replay. EEA-4 adds checks before
public host start and admission of already-retained outcomes. Workflow provides
neither a concrete owner adapter nor an effect.

## Documentation contract

Every architecture boundary directory contains substantive `index.md`,
`schematics.md`, and `implementation.md` documents. Package and module
directories use Python names; public-class directories use exact class names.
Architecture-relevant code, documentation, diagrams, and mapped tests change
together.

`docs/tasks/` provides delivery context but does not substitute for this tree.
Accepted behavioral contracts remain under `docs/contracts/` and source/tests
remain authoritative executable evidence.

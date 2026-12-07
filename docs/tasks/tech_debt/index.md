# Technical-debt tasks

This directory indexes bounded cleanup and maintainability work in
`projectkoios-workflow`.

Technical-debt records must state the current defect or cost, affected scope,
validation required, and the condition that makes the work actionable. They do
not authorize unrelated refactoring or change contract status.

## Current priority

The source-mirrored
[iterative development architecture](projectkoios/workflow/runtime/development/20261206a-iterative-development-architecture.md)
is complete and independently reviewed. Current refinements define the
[canonical CPN and SNAKES sibling-package architecture](projectkoios/petrinet/20261206d-cpn-snakes-sibling-architecture.md), the
[experimental CPN/SNAKES adapter spike](projectkoios/petrinet/20261206e-experimental-cpn-snakes-adapter-spike.md),
and the
[deterministic development-cycle vectors](projectkoios/workflow/runtime/development/20261206c-deterministic-development-cycle-vectors.md).
An exact optional SNAKES spike may proceed after the package architecture review; production reliance remains gated while cross-repository task routing is unresolved.

Do not start another internal-organization project merely to make the experimental runtime more comprehensive. Preserve the completed [canonical durable pure-action path](../integrations/canonical_durable_pure_action_path.md) as evidence rather than extending it into a competing firing engine.

The first task-automation consumer exposed one concrete persistence boundary: generic marking state must not depend on a `pure_action` compilation codec. The bounded [standard CPN marking-state serialization](projectkoios/petrinet/cpn/20261208a-standard-marking-state-serialization.md) task addresses that consumer requirement without authorizing a broader codec migration.

## Ordered CPN API refactoring queue

Complete these one at a time. Do not overlap their implementation or turn package initializers into export registries.

- [x] [Decompose the canonical CPN API into semantic packages](projectkoios/petrinet/cpn/20261207a-semantic-package-decomposition.md).
- [x] [Correct CPN identifier and field vocabulary](projectkoios/petrinet/cpn/20261207b-identifier-field-vocabulary.md).
- [ ] [Simplify the SNAKES engine constructor surface](projectkoios/petrinet/cpn/20261207c-snakes-engine-constructor-surface.md).
- [ ] [Make SNAKES collaborator direction explicit](projectkoios/petrinet/cpn/20261207d-directional-snakes-collaborator-names.md).
- [ ] [Make complex CPN records keyword-only](projectkoios/petrinet/cpn/20261207e-keyword-only-complex-records.md).
- [ ] [Add canonical firing-input construction from selection](projectkoios/petrinet/cpn/20261207f-firing-input-from-selection.md).
- [ ] [Add checked accessors for closed CPN results](projectkoios/petrinet/cpn/20261207g-checked-result-accessors.md).

## Deferred tasks

- [Harden the Project Koios SNAKES fork for Workflow consumption](projectkoios/petrinet/snakes/20261206b-projectkoios-fork-hardening.md)
  in `projectkoios-snakes` after cross-repository task routing is defined; do
  not implement fork hardening in this repository.
- [Remove private Workflow SDK contract duplicates](remove_private_sdk_contract_duplicates.md)
  only when a concrete duplicate blocks packaging or a second owner.
- [Retire the experimental pure-action surface](retire_experimental_action_surface.md)
  after the second-owner result and before broader SDK adoption or a supported
  pure external-firing declaration.

## Completed organization evidence

- [Pure-action internal organization](pure_action_internal_organization_evidence.md)
  records the completed validation and module split.
- [SQLite private-boundary consolidation](sqlite_private_boundary_consolidation_evidence.md)
  records the completed private database organization.
- [Durable-history internal organization](durable_history_internal_organization_evidence.md)
  records the completed replay and lifecycle module split.

The older planning documents remain as historical rationale; they are not
current authorization for further refactoring.

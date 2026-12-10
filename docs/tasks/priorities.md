# Workflow task priorities

## Current direction

The QE saved-state pilot demonstrates concrete value for authoritative source
admission, atomic durable pure execution, and owner-independent replay. The
clean-pinned Simulations and Ingestion evidence also shows that the long-term
reusable unit is a Task, not an isolated provider call:

- a parent Workflow contains Task instances;
- a Workflow is itself a composite Task when invoked by a parent;
- a workflow-backed Task receives a distinct child Workflow run;
- owner repositories retain their typed actions, events, results, codecs, and
  provider-specific Task records; and
- handlers, firers, and child Workflow run services execute Tasks without becoming
  durable Task definitions.

The current investment rule is therefore:

> Preserve owner-facing Task and Workflow contracts. Build a common composition
> model from real owner evidence, and apply Workflow's durable pure execution
> machinery only to Tasks whose semantics are effect-free.

The existing Simulations `PwDftScfWorkflowFacade`, typed actions/events, local
SNAKES implementation, and QE/VASP Task split remain authoritative owner
architecture. Workflow's QE artifact-set path is a bounded pure Task candidate,
not a replacement for calculator registration, submission, or reconciliation.
The deterministic development Task-run candidate is the first Workflow-owned
task-automation consumer, but its fake effects establish no production owner
adapter or general effectful adoption.

Existing `pure-action` names remain compatibility and evidence names. A future
accepted surface may use `pure Task execution`; no rename occurs without an
explicit compatibility migration.

## Now — preserve the adapter and first task-automation consumer

- [x] Review the source-mirrored
  [canonical CPN and SNAKES sibling-package architecture](tech_debt/projectkoios/petrinet/20261206d-cpn-snakes-sibling-architecture.md),
  including actual `Cpn*` declarations in focused modules, a minimal package
  initializer, and its Mermaid class, translation, trust-boundary, firing,
  migration, and implementation diagrams.
- [x] Completed the
  [experimental CPN/SNAKES adapter spike](tech_debt/projectkoios/petrinet/20261206e-experimental-cpn-snakes-adapter-spike.md)
  with optional `projectkoios-snakes` revision
  `c959528c3b35c12563b7ba291ca036e1ebb58f7e`, canonical reconstruction,
  restricted provenance, complete firing-audit conformance, and real cyclic
  restart vectors.
- [x] Implemented and validated the bounded
  [deterministic development Task-run vertical slice](integrations/deterministic_development_task_run_vertical_slice.md):
  implementation attempt one, `CHANGES_REQUIRED`, implementation attempt two,
  `NO_BLOCKING_FINDINGS`, and a separate `human_decision_required` stop. The
  slice reuses shared runtime history, restarts at every durable boundary, and
  replays without invoking effects.
- [ ] Complete the larger
  [deterministic development-cycle vectors](tech_debt/projectkoios/workflow/runtime/development/20261206c-deterministic-development-cycle-vectors.md)
  only through a separately reviewed expansion. The current slice does not
  implement architecture discovery, refactoring, human-decision admission, or
  terminal completion.
- [ ] Keep the
  [Project Koios SNAKES fork hardening task](tech_debt/projectkoios/petrinet/snakes/20261206b-projectkoios-fork-hardening.md)
  deferred until cross-repository task routing can transfer it to one tracked
  `projectkoios-snakes` owner task. Production reliance remains blocked on its
  regression, repository, release-policy, and LGPL packaging gates.

## Next — preserve the integrated candidate before promotion

- [ ] Preserve the completed
  [composition model](integrations/task_workflow_composition_model.md) and
  [integration evidence](integrations/task_workflow_candidate_integration_evidence.md).
- [ ] Preserve the accepted pinned
  [two-owner Task and Workflow inventory](integrations/task_workflow_owner_inventory.md),
  including Simulations' calculator-neutral SCF topology and QE/VASP
  specialization plus Ingestion's pure A/B, atomic publication, query, and
  no-child-route classifications. Refresh the Simulations inventory against
  current owner source before adapter or adoption work.
- [ ] Preserve the
  [selective Simulations adoption boundary](integrations/simulations/selective_runtime_adoption.md)
  while documenting that the SCF Workflow contains backend-specialized Task
  work and may later be exposed as a Task to a parent.
- [ ] Treat KSD historical campaigns as discovery inputs, not authoritative
  Workflow definitions. KSD owns any prospective campaign descriptor and the
  traceable mapping to observed scripts and retained artifacts; Workflow does
  not infer Task boundaries, authority, retries, or provenance from directory
  layout.
- [ ] Preserve the clean immutable Ingestion pin
  `df29924c72722fbd2eaef524ba8415cdb31c894f` as the independent owner evidence.
  Keep any future adapter, strict A/B codecs, canonical-byte parity, and owner
  adoption behind their separate gates.
- [ ] Keep the completed
  [canonical durable pure-action path](integrations/canonical_durable_pure_action_path.md)
  unchanged as enabling evidence.

Do not add another replay variant, persistence layer, or internal orchestration
record unless the composition work exposes a concrete missing safety property.

## Then — freeze the contract and validate implementations separately

- [ ] Preserve the Simulations- and Ingestion-accepted
  [Task and Workflow source-contract candidate](integrations/task_workflow_source_contract_candidate.md)
  as the exact documentation freeze for concrete `Task` and
  `Workflow(Task)` contracts without expanding SDK `0.1.0a1`.
- [ ] Preserve the accepted
  [implementation plan](integrations/task_workflow_contract_implementation_plan.md),
  [frozen-alpha witness](integrations/task_workflow_slice_0_frozen_alpha_witness.md),
  [Slice 1 request](integrations/task_workflow_slice_1_bounded_request.md), and
  integrated evidence without implying promotion, adoption, or release.
- [ ] Encapsulate the durable pure-action runtime as the supported pure Task
  execution strategy only through an explicit compatibility migration that
  preserves current identities and bytes.
- [ ] Start no Ingestion pure pilot until the owner supplies a narrow adapter,
  strict A/B codecs, immutable source authority, and retained-evidence replay.
- [ ] Add child Workflow run lifecycle, terminal delivery, cancellation,
  containment, and replay only as separately reviewed Workflow-owned slices.
  Keep parent and child commits separate and infer neither cross-run atomicity
  nor global quiescence.
- [ ] Keep Ingestion managed verification and publication behind the effectful
  integration gate; do not manufacture a child Workflow for either.
- [ ] Close only the minimum plan/profile, packaging, compatibility,
  source-authority, and worker-isolation gaps required by accepted owner
  contracts.
- [ ] Then activate the
  [experimental surface retirement](tech_debt/retire_experimental_action_surface.md)
  and [broader adoption gate](integrations/broader_adoption_gate.md).

## Later — separately gated capabilities

- [ ] Effect dispatch, reconciliation, cancellation, retries, and ambiguous outcomes
  remain behind the [effectful integration gate](integrations/effectful_integration_gate.md).
- [ ] A Workflow-backed implementation of the Simulations SCF facade may be
  evaluated only after that gate passes and only through owner-controlled
  behavioral-equivalence tests covering both QE and VASP Task routes.
- [ ] Direct owner inheritance from accepted SDK Task/Workflow ABCs may replace an
  adapter only after compatibility evidence proves that it preserves the owner
  API and dependency direction.
- [ ] Global multi-occurrence scheduler replay and complete CPN-bindings replay are
  deferred until a real owner requires them.
- [ ] Explicit connection-adapter records are deferred until pinned owner
  evidence requires a non-equal connection and supplies deterministic conversion
  semantics and acceptance tests.
- [ ] Adapter-only composition is deferred unless audit, security, or provenance
  policy requires an adapter witness even for exactly equal endpoints.
- [ ] Hierarchical execution is deferred unless a replacement architecture
  decision explicitly retires the flat-executable-net invariant.

## Explicitly not prioritized

- flattening QE and VASP into a universal provider Task record;
- treating a complete owner Workflow as one permanently opaque atomic firing;
- replacing Simulations' current SCF facade or local SNAKES lifecycle;
- making protected owner code import Workflow service, persistence, compiler, or
  CPN runtime implementations;
- effectful execution through the pure `Firer` boundary;
- converting every numerical helper into a Task;
- changing the active `ksdft2effmass` experiment refactor without owner
  coordination;
- infrastructure growth justified only by internal architectural completeness;
  or
- claiming full CPN-bindings conformance from bounded experimental records.

## Revisit conditions

Revisit the ordering only when at least one of the following occurs:

- the two owner shapes cannot share a Task/Workflow contract without a concrete
  semantic conflict;
- a production pure Task requires guarantees absent from the durable QE path;
- an owner requests durable effect lifecycle behavior and the effectful gate has
  accepted semantics; or
- operating evidence shows that an existing owner architecture cannot satisfy a
  required durability, concurrency, or replay property.

## Completed evidence

- [x] Completed the source-mirrored
  [iterative development architecture task](tech_debt/projectkoios/workflow/runtime/development/20261206a-iterative-development-architecture.md),
  including restricted SNAKES and development runtime package/class diagrams,
  separate technical-review and human-decision gates, and independent
  Mothership and Bootstrap review with no remaining blocking findings.
- [x] Integrated the deterministic development Task-run candidate with the
  shared runtime event history. State-bearing events use standard Project Koios
  typed JSON, effect dispatch is durable-before-invocation, externally completed
  results recover without redispatch, and replay is effect-free.
- [x] Migrated architecture diagram filenames from `schematic.md` to the
  enforced plural `schematics.md` convention. Forty-two legacy diagram bodies are exact renames; eight source, definition, CPN, runtime, persistence, and parent diagrams contain reviewed architecture updates.
- [x] Established the canonical durable pure-action path, real QE owner slice,
  and owner-independent compact, CPN, lifecycle, and safety replay.
- [x] Built and validated the frozen standalone SDK `0.1.0a1` non-release
  artifact and clean owner-consumption boundary.
- [x] Recorded the lean
  [`ksdft2effmass` capability migration](integrations/ksdft2effmass_workflow_capability_migration.md).
- [x] Completed child Workflow run
  [intent](integrations/workflow_backed_task_child_workflow_run_intent_foundation.md),
  [creation/reconciliation](integrations/workflow_backed_task_child_workflow_run_creation_reconciliation_foundation.md),
  and [coordination](integrations/workflow_backed_task_child_workflow_run_creation_coordination_foundation.md)
  foundations.
- [x] Classified the full-runtime and SDK-owned child boundaries in the
  [Workflow SDK boundary classification](integrations/workflow_sdk_boundary_classification.md).
- [x] Integrated and validated Task/Workflow Slices 1–4 and Mothership
  serialization as recorded in the
  [candidate integration evidence](integrations/task_workflow_candidate_integration_evidence.md).
- [x] Obtained renewed Simulations and Ingestion review of the integrated
  candidate with no blocking findings. Authoritative-source mapping, refreshed
  Simulations inventory, Ingestion adoption materials, promotion, production
  adapters, lifecycle, effects, release, and deployment remain separately gated.

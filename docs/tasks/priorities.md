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

## Completed enabling evidence

- The durable CPN commit service is the canonical experimental write direction.
- Compact-only writing is compatibility behavior with no production execution
  callers.
- The QE source adapter and durable vertical slice prove one real owner path.
- Simulations draft pull request 16 proves its unreleased standalone SDK pin can
  be built from exact public Workflow source and consumed in owner CI without
  installing the full Workflow runtime.
- The QE adversarial matrix now binds exact intermediate identities, maps current
  negative coverage, and proves reopened post-replay absence of exact owner
  bytes and private owner values without adding runtime infrastructure.
- The standalone SDK now has a two-build reproducible non-release artifact
  candidate with exact source, `RECORD`, clean-install, and Simulations
  compatibility evidence. Exact committed-source correction evidence now
  includes the packaged license, complete wheel inspection, isolated
  installation, and repeated Simulations compatibility. The operator selected
  retaining `0.1.0a1`. The candidate is not canonical and no release is
  authorized.
- Compact replay, CPN refiring, lifecycle replay, and bounded safety-state
  reconstruction do not reinvoke the owner.
- The lean
  [`ksdft2effmass` capability migration](integrations/ksdft2effmass_workflow_capability_migration.md)
  identifies the byte-identical CPN kernel as the first deduplication slice,
  keeps scientific contracts downstream, and treats the unconsumed legacy
  WorkflowRun/control/persistence stack as a deprecation candidate rather than
  an upstream parity target.
- The
  [workflow-backed Task child Workflow run intent foundation](integrations/workflow_backed_task_child_workflow_run_intent_foundation.md)
  now proves exact parent-Task/declared-child-route correlation, value/evidence
  export declarations, retry-versus-recurrence idempotency, strict canonical
  intent bytes, and durable pre-effect retention without creating a child
  Workflow run or granting owner effects.
- The
  [child Workflow run creation and reconciliation foundation](integrations/workflow_backed_task_child_workflow_run_creation_reconciliation_foundation.md)
  now relates Task attempts to one preallocated child identity, makes changed
  initial creation records conflict, and retains immutable closed observations.
- The
  [child Workflow run creation coordination foundation](integrations/workflow_backed_task_child_workflow_run_creation_coordination_foundation.md)
  now retains a dispatch before creator invocation, fails closed on ambiguity,
  reconciles through a separate registry-observer port, and explicitly relates
  child-role identities to actual runtime identities. No production owner
  registry adapter or lifecycle/export/cancellation behavior is claimed.
- The
  [Workflow SDK boundary classification](integrations/workflow_sdk_boundary_classification.md)
  classifies every exported child Workflow run type as an owner-facing SDK
  candidate, Workflow orchestration implementation, or persistence adapter;
  underscore modules remain private. Simulations review found the candidate is
  not yet a closed or minimal SDK surface; identity closure, exact child inputs,
  nominal authority/provenance, narrow adapter DTOs, and plan/profile closure
  are the five promotion blockers. Architecture tests enforce the current
  dependency direction and keep SDK
  `0.1.0a1` unchanged.

Existing `pure-action` names remain compatibility and evidence names. A future
accepted surface may use `pure Task execution`; no rename occurs without an
explicit compatibility migration.

## Now — establish the composition model

1. Resolve the five blockers now recorded after owner review of the
   [Workflow SDK boundary classification](integrations/workflow_sdk_boundary_classification.md):
   close transitive identities, bind exact admitted child inputs, separate
   authority/provenance nominally, narrow adapter DTOs, and prove plan/profile
   closure. Re-run applicable owner review before designing child
   Workflow run lifecycle reconstruction.
   Lifecycle must not imply automatic duplicate creation, owner-effect replay,
   parent advancement, or export admission. Production owner-authorized creator
   and registry adapters remain separately gated.
2. Complete the
   [Task and Workflow composition model](integrations/task_workflow_composition_model.md).
3. Preserve the accepted
   [two-owner Task and Workflow inventory](integrations/task_workflow_owner_inventory.md),
   including Simulations' calculator-neutral SCF topology and QE/VASP
   specialization plus Ingestion's pure A/B, atomic publication, query, and
   no-child-route classifications.
4. Preserve the
   [selective Simulations adoption boundary](integrations/simulations/selective_runtime_adoption.md)
   while documenting that the SCF Workflow contains backend-specialized Task
   work and may later be exposed as a Task to a parent.
5. Treat KSD historical campaigns as discovery inputs, not authoritative
   Workflow definitions. KSD owns any prospective campaign descriptor and the
   traceable mapping to observed scripts and retained artifacts; Workflow does
   not infer Task boundaries, authority, retries, or provenance from directory
   layout.
6. Preserve the clean immutable Ingestion pin
   `df29924c72722fbd2eaef524ba8415cdb31c894f` as the independent owner evidence.
   Keep any future adapter, strict A/B codecs, canonical-byte parity, and owner
   adoption behind their separate gates.
7. Keep the completed
   [canonical durable pure-action path](integrations/canonical_durable_pure_action_path.md)
   unchanged as enabling evidence.

Do not add another replay variant, persistence layer, or internal orchestration
record unless the composition work exposes a concrete missing safety property.

## Next — freeze the contract and validate implementations separately

1. Preserve the Simulations- and Ingestion-accepted
   [Task and Workflow source-contract candidate](integrations/task_workflow_source_contract_candidate.md)
   as the exact documentation freeze for nominal `Task`, `AtomicTask(Task)`,
   and `Workflow(Task)` contracts without expanding SDK `0.1.0a1`.
2. Preserve the exact Simulations- and Ingestion-accepted
   [Task/Workflow implementation and compatibility plan](integrations/task_workflow_contract_implementation_plan.md),
   completed [frozen-alpha witness](integrations/task_workflow_slice_0_frozen_alpha_witness.md),
   and owner-reviewed [bounded Slice 1 request](integrations/task_workflow_slice_1_bounded_request.md).
   Await separate authorization for that exact first
   `projectkoios-workflow-sdk==0.2.0a1` code slice.
3. Encapsulate the durable pure-action runtime as the supported pure Task
   execution strategy only through an explicit compatibility migration that
   preserves current identities and bytes.
4. Start no Ingestion pure pilot until the owner supplies a narrow adapter,
   strict A/B codecs, immutable source authority, and retained-evidence replay.
5. Add child Workflow run lifecycle, terminal delivery, cancellation,
   containment, and replay only as separately reviewed Workflow-owned slices.
   Keep parent and child commits separate and infer neither cross-run atomicity
   nor global quiescence.
6. Keep Ingestion managed verification and publication behind the effectful
   integration gate; do not manufacture a child Workflow for either.
7. Close only the minimum plan/profile, packaging, compatibility,
   source-authority, and worker-isolation gaps required by accepted owner
   contracts.
8. Then activate the
   [experimental surface retirement](tech_debt/retire_experimental_action_surface.md)
   and [broader adoption gate](integrations/broader_adoption_gate.md).

## Later — separately gated capabilities

- Effect dispatch, reconciliation, cancellation, retries, and ambiguous outcomes
  remain behind the [effectful integration gate](integrations/effectful_integration_gate.md).
- A Workflow-backed implementation of the Simulations SCF facade may be
  evaluated only after that gate passes and only through owner-controlled
  behavioral-equivalence tests covering both QE and VASP Task routes.
- Direct owner inheritance from accepted SDK Task/Workflow ABCs may replace an
  adapter only after compatibility evidence proves that it preserves the owner
  API and dependency direction.
- Global multi-occurrence scheduler replay and complete CPN-bindings replay are
  deferred until a real owner requires them.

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

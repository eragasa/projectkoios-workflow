# Integration tasks

This directory indexes work that integrates Workflow-owned contracts and runtime
behavior with external owner repositories. Integration tasks preserve owner
boundaries, identify exact contract versions, and distinguish fixture review
from runtime adoption.

## Architecture iteration 2 sequence

1. Establish the
   [Task and Workflow composition model](task_workflow_composition_model.md): a
   parent contains Tasks, a Workflow is a composite Task, and a workflow-backed
   Task creates a distinct child Workflow run.
2. Use the
   [two-owner Task and Workflow inventory](task_workflow_owner_inventory.md) to
   constrain the common model while preserving the
   [selective Simulations adoption boundary](simulations/selective_runtime_adoption.md).
3. Preserve the Simulations- and Ingestion-accepted
   [Task and Workflow source-contract candidate](task_workflow_source_contract_candidate.md)
   as the exact common-contract freeze. Implementation and standalone-SDK
   expansion remain separately gated.
4. Preserve the exact Simulations- and Ingestion-accepted
   [Task/Workflow implementation and compatibility plan](task_workflow_contract_implementation_plan.md),
   no-code [Slice 0 frozen-alpha witness](task_workflow_slice_0_frozen_alpha_witness.md),
   and owner-reviewed [Slice 1 bounded request](task_workflow_slice_1_bounded_request.md).
   Slices 1–4 and the later child-run organization and Mothership serialization
   corrections are integrated on `master`; the exact revisions, validation, and
   non-promotion boundaries are recorded in the
   [candidate integration evidence](task_workflow_candidate_integration_evidence.md).
5. Build the Workflow-owned workflow-backed Task route independently of consumer migration.
   The [child Workflow run intent foundation](workflow_backed_task_child_workflow_run_intent_foundation.md),
   [creation/reconciliation evidence foundation](workflow_backed_task_child_workflow_run_creation_reconciliation_foundation.md),
   and [creation coordination foundation](workflow_backed_task_child_workflow_run_creation_coordination_foundation.md)
   now retain exact occurrence-stable intent, a preallocated child target,
   Task-attempt relations, durable-before-effect dispatch, explicit runtime
   relations, and immutable creator/registry evidence. The
   [Workflow SDK boundary classification](workflow_sdk_boundary_classification.md)
   now separates the earlier full-runtime owner-facing candidates from Workflow
   orchestration, persistence adapters, private implementation, and the later
   SDK-owned candidate. The integrated candidate implements SDK-owned identity
   closure, exact admitted child inputs, nominal authority/provenance, narrow
   DTOs, and plan/profile closure. Renewed Simulations and Ingestion reviews
   found no blocking candidate-review issue; the exact outcomes and deferred
   owner gaps are recorded in the
   [candidate integration evidence](task_workflow_candidate_integration_evidence.md).
   Promotion, adoption, and lifecycle expansion remain separately gated.
   Optional KSD evidence is not a second-owner gate, and the generic coordinator
   has no production owner registry adapter.
   Add terminal delivery and cancellation only as separately reviewed slices.
6. Follow the lean
   [`ksdft2effmass` workflow capability migration](ksdft2effmass_workflow_capability_migration.md):
   deduplicate the already-identical CPN kernel first, retain owner science,
   archive only evidenced history readers, and deprecate legacy runtime
   overgrowth rather than porting it wholesale.
7. Use the revised [second owner common-contract review](second_owner_pilot.md)
   and clean-pinned Ingestion inventory to constrain pure Task composition,
   effectful isolation, queries, and the valid absence of a child route. A pure
   implementation remains gated on an Ingestion-owned adapter and strict codecs.
8. Treat the completed
   [canonical durable pure-action path](canonical_durable_pure_action_path.md) as
   the implementation candidate for pure Task execution. Preserve its
   current names and bytes until an explicit compatibility migration.
9. Use the
   [deterministic development Task-run vertical slice](deterministic_development_task_run_vertical_slice.md)
   as the first task-automation consumer of canonical CPN and restricted SNAKES
   execution. It extends the shared runtime event history with complete
   state-bearing events rather than creating a development-specific repository.
   Pi, Git mutation, human-decision admission, and production adapters remain
   excluded.
10. Close remaining [pure-firing foundations](pure_firing_foundations.md) only to
    the extent required by the two-owner Task model and a supported pure route.
11. Complete remaining
    [pure-firing vertical-slice](pure_firing_vertical_slice.md) release and
    worker-isolation gates.
12. Pass the [broader SDK adoption gate](broader_adoption_gate.md).
13. Use the
    [References PDF-provision compiled-binding acceptance](../projectkoios/workflow/effectful/compiler/runtime/owner/acceptance.md)
    as bounded generic compiler/runtime continuity evidence. Its unchanged
    synthetic owner identities fail closed against canonical Workflow identity,
    so it does not establish exact external-owner acceptance. Address the
    [effectful integration gate](effectful_integration_gate.md) only when an
    owner requests durable production effect orchestration.
14. Reconstruct the missing current-contract capability through the bounded
    [pure Workflow execution Slice 1](pure_workflow_execution_slice_1.md).
    Keep the CPN marking as the sole scheduling truth, admit only pure Task
    methods, retain exact compiler-bound Task steps, and replay without owner
    invocation. Durable persistence and package cleanup remain later slices.
15. Use the documentation-only
    [durable pure Workflow execution design](durable_pure_workflow_execution_design.md)
    to add append-only restart and compact owner-free replay without retaining
    owner payload bodies, creating a second scheduler, or conflating repository
    failures with Workflow outcomes. Implement its DPE checkpoints only under
    separate authorization.
16. Close the effectful occurrence, attempt, and generic-history ownership gap
    through the documentation-only
    [effectful runtime identity and history architecture](effectful_runtime_identity_and_history_architecture.md).
    Workflow owns deterministic identity and history semantics; application
    composition supplies one repository and explicit attempt authorization;
    owner journals remain separate authorities.
17. Use the documentation-only
    [effectful Workflow execution architecture](effectful_workflow_execution_architecture.md)
    to define one marking-driven scheduler, one nominal owner-host invocation
    boundary, intent-before-entry ordering, retained-outcome replay, and
    fail-closed crash behavior without extending the pure-only executor or
    invoking an owner effect. Implement EEA checkpoints only under separate
    authorization.

## Existing evidence

Detailed bounded evidence remains indexed by the foundations task, including
selected-binding construction, source authority, reservation, owner invocation,
pure CPN firing, atomic persistence, compact replay, CPN refiring, lifecycle
replay, safety-state reconstruction, and the real QE vertical slice. The historical
[Mothership dependency merge-head repin evidence](mothership_dependency_merge_head_repin_evidence.md)
and current
[repository Task transcript repin evidence](mothership_repository_task_transcript_repin_evidence.md)
record the exact owner-designated source updates, complete Workflow validation,
wheel integration, and downstream exact-pin consequences. The
[SDK reproducible artifact candidate](sdk_alpha_reproducible_artifact_candidate.md)
separately records non-releasing wheel, metadata, installation, and owner
compatibility evidence. Exact committed-source evidence now verifies the
license-package correction; two public-clone rebuilds and Workflow CI also
passed. The operator selected retaining `0.1.0a1`. Any release authorization
remains outstanding.

That evidence establishes one pure atomic route. The child foundations
additionally establish durable pre-effect intent, retry/recurrence idempotency,
one preallocated child target, distinct Task-attempt reconciliation,
durable-before-effect creation dispatch, explicit child-role-to-runtime
relations, and immutable closed creator/registry evidence. The integrated
unreleased SDK-owned candidate provides the corresponding definition, plan, and
narrow child-run contract shapes without promoting them. The coordinator invokes
only configured nominal ports; no production owner child registry adapter is
established. The evidence does not establish a public or stable Task/Workflow
SDK contract, owner adoption, terminal delivery, cancellation, effect lifecycle,
global scheduler replay, or complete CPN-bindings conformance.

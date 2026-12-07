# `projectkoios.workflow.runtime.development` architecture

> **Status: bounded deterministic candidate implemented.** The broader
> multi-phase architecture remains provisional. Mothership remains the authority
> for immutable Task definitions and acceptance statements.

## Responsibility

The development runtime coordinates repeated occurrences of Mothership-owned
Tasks through architecture, exploratory implementation, technical review,
production-slice implementation, and refactoring cycles. It does not move Task
semantics, acceptance criteria, or human authority into Workflow.

A Mothership Task is an immutable non-executable work definition. A development
phase occurrence is Workflow run state. Repeating architecture or
implementation creates another occurrence or attempt; it does not mutate the
Task definition or encode a cycle in the Mothership Task graph.

The target architecture supports three nested cycles:

1. **architecture discovery** — architecture, bounded exploratory spike, and review repeat until technical review reports no blocking finding and any required architecture decision reference is admitted;
2. **production slice** — reviewed slice architecture, implementation, and review repeat until technical review reports no blocking finding and any required slice decision reference is admitted; and
3. **refactoring** — architecture update, refactor implementation, and review repeat until the technical completion predicate and any separate required human gate are satisfied.

The early implementation phase is explicitly exploratory. Its output may inform
architecture but is not production adoption evidence unless a later reviewed
slice admits it.

Architecture convergence requires retained references to at least the class
model, data-flow model, runtime interfaces, persistence/restart boundary,
ownership boundary, failure behavior, and slice acceptance criteria. Artifact
contents remain in their owning repositories; Workflow retains bounded
identities and digests.

The implemented first slice covers only the production implementation/review correction loop: implementation attempt one, `CHANGES_REQUIRED`, implementation attempt two, `NO_BLOCKING_FINDINGS`, and a stop at `human_decision_required`. Architecture discovery, refactoring, human-decision admission, and terminal completion remain deferred.

The central application service is [`DevelopmentRunCoordinator`](DevelopmentRunCoordinator/), the sole writer for one development net instance. The deferred human-gate contract remains documented separately as [`HumanDecisionReference`](HumanDecisionReference/).

Technical review outcome and human authority remain separate. A review may route work to architecture, implementation, or evidence collection. A no-blocking-finding result cannot satisfy a human gate or authorize commit, merge, release, deployment, publication, or acceptance.

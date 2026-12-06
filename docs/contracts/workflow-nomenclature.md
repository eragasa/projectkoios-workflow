# Workflow nomenclature

## Status

This document defines the canonical vocabulary for Workflow architecture,
owner integrations, runtime contracts, and SDK discussions. Code and documents
must use these terms consistently. The experimental child Workflow run surface
has no legacy compatibility aliases.

## SDK and implementation boundaries

- **Workflow SDK**: the owner-facing contracts and integration tools used to
  build against Workflow without depending on private implementation details.
  An SDK is a capability boundary; it is not defined by a particular wheel.
- **SDK distribution**: a packaged subset of the Workflow SDK. The current
  `projectkoios-workflow-sdk==0.1.0a1` distribution contains only the accepted
  pure-firing surface.
- **Workflow runtime**: Workflow-owned execution, persistence, replay, and
  orchestration implementations. Runtime implementation classes are not
  automatically SDK contracts.
- **Port**: a nominal ABC through which Workflow invokes or observes an external
  capability.
- **Adapter**: an owner- or infrastructure-supplied implementation that maps a
  port to an authoritative external system.

## Task and Workflow composition

- **Task**: the parent-visible unit of work.
- **Workflow**: a composite Task.
- **Workflow-backed Task**: a Task implemented by a separately compiled and
  persisted Workflow.
- **Child Workflow run**: the distinct runtime entity created for one
  workflow-backed Task occurrence. It is not called a “child Task.”
- **Workflow-backed Task route**: the execution route that prepares, creates,
  observes, and eventually admits results from a child Workflow run.
- **Workflow-backed Task binding**: the immutable relation from the parent Task
  definition and instance to the declared child Workflow definition and
  execution plan.

Python names use `ChildRun` as the compact form of **child Workflow run** and
module names use `child_workflow_run_*`. `ChildTask` and `child_task_*` are not
accepted synonyms.

These generic terms do not retroactively classify owner records merely because
their historical names contain `Task` or `Workflow`. For example, an owner
`task_id` remains an owner correlation identity unless an explicit reviewed
adapter maps it to a Workflow Task identity. Vocabulary conformance does not
establish runtime adoption.

## Invocation and durability

- **Task invocation**: one parent request to perform a Task instance.
- **Task occurrence**: one logical occurrence of a Task route in a parent
  Workflow run.
- **Task attempt**: one operational attempt under a stable Task occurrence.
- **Child Workflow run intent**: the durable declaration of the exact child
  Workflow definition, execution plan, subject, parent correlation, admitted
  input bindings, and export declarations required by one Task occurrence. The
  current experimental record does not yet satisfy the admitted-input part of
  this definition and is not an SDK contract.
- **Child Workflow run creation permit**: evidence that exact intent was
  durably retained. It grants orchestration admission only.
- **Child Workflow run creation request**: the occurrence-stable identity shared
  by initial creation and all exact-target reconciliation attempts.
- **Child Workflow run creation attempt**: an immutable relation between one
  Task attempt and the stable creation request.
- **Child Workflow run creation dispatch**: the immutable durable claim that
  authorizes one configured creator invocation for the exact request.

Retry reuses the occurrence, intent, creation request, and preallocated child
Workflow run target. Recurrence creates a new occurrence and therefore new
intent and creation request.

## Observation and evidence

- **Observation**: a report obtained from an identified authoritative source.
- **Evidence**: the immutable persisted representation of an observation or an
  invocation result.
- **Child Workflow run runtime relation**: the explicit mapping from dedicated
  preallocated child-role identities to actual core Workflow runtime
  identities.
- **Runtime success**: a Workflow operational outcome.
- **Owner acceptance**: owner-controlled domain or scientific acceptance.
  Runtime success never implies owner acceptance.

## Required distinctions

The following identities and concepts remain distinct:

- parent Workflow run and child Workflow run;
- Task invocation, occurrence, and attempt;
- intent, permit, creation request, operation, dispatch, observation, and
  evidence;
- preallocated child-role identity and actual runtime identity;
- creation authority, registry-observation authority, provider authority, and
  scientific authority;
- retry and recurrence; and
- runtime success, terminal export admission, and owner acceptance.

A child Workflow run creator may attempt only the exact durably dispatched
request. Reconciliation observes only the exact original target and never
creates an automatic duplicate.

The current owner-facing candidate and implementation split is recorded in the
[Workflow SDK boundary classification](../tasks/integrations/workflow_sdk_boundary_classification.md).

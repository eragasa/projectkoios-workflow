# `projectkoios.workflow.sdk` architecture

> **Status:** unreleased `0.2.0a1` candidate. The pure `Firer` profile and the
> Task/Workflow candidate are implemented locally, but no artifact is designated
> and no external owner adoption, release, or deployment is authorized.

## Responsibility

The SDK is the candidate stable dependency surface for owner integrations. It
owns frozen slotted records, nominal runtime-enforced ABCs, content identities,
bounded consumer-facing codecs, and immutable Task-level CPN authoring
contracts. It contains no scheduler, database, service registry, CPN execution
engine, mutable marking store, owner semantics, or domain payload repository.

Workflow owns the common `Firer` ABC for one pure Task execution.
Consumers encapsulate it in owner-specific nominal ABCs and retain their typed
requests, results, scientific semantics, and provider specializations. `Firer`
remains distinct from `CpnTransitionFirer`, which computes CPN successors.

The Task/Workflow source model describes immutable, acyclic, non-executable
source definitions. The SDK Task is a nominal subclass of
`projectkoios.tasks.base.Task` and adds one bounded mini CPN net with canonical
constructor and method boundaries. `Workflow` is the composite Task specialization.
Workflow service compiles those definitions and owns occurrences, scheduling,
effects, persistence, restart, replay, reconciliation, and completion. A
Workflow child creates a distinct child Workflow run; the source definition
itself does not execute.

## Packaging baseline

- source repository: `projectkoios-workflow`;
- Python apartment and build root: `python/`;
- source root: `python/src/projectkoios/workflow/sdk/`;
- source-mirrored test root: `python/tests/projectkoios/workflow/sdk/`;
- distribution: `projectkoios-workflow-sdk`;
- public import root: `projectkoios.workflow.sdk`;
- candidate version: `0.2.0a1`;
- runtime dependency: Mothership distribution `projectkoios==0.0.0` from an
  exact externally proven artifact/source statement;
- serialization: Mothership's actual `projectkoios.serialization` and
  `BaseTypedRecord`;
- runtime extension enforcement: nominal ABCs, not structural protocols; and
- package initializers: documentation and constants only, with semantic leaf
  imports for candidate symbols.

The development workspace is pinned to Mothership commit
`95d44ffaa8cb03700120c92b395cbc2bc8e6367e`, which supplies the required
`projectkoios.tasks.base.Task` module, and bounded subclass/serialization
feasibility has passed. [`WF-ISSUE-0019`](../issues/WF-ISSUE-0019.md) remains
open for exact dependency-artifact designation and external adoption evidence.
The SDK does not authorize copying the Mothership type locally.

The SDK does not authorize effects, owner migration, release, or deployment.
SDK compatibility is versioned independently from service internals. The
historical `0.1.0a1` imports and bytes are not frozen constraints because no
external consumer was authorized to adopt them.

## Related documents

The current pure-profile inventory is recorded in
[`public_api.md`](public_api.md), and its typed serialization contract in
[`serialization.md`](serialization.md). The active source-mirrored authoring
architecture is divided among [`cpn/`](cpn/), [`task/`](task/), and
[`workflow/`](workflow/). Canonical constructor, argument, result, and error
mappings are under [`task/boundary/`](task/boundary/); compile-time child Task
composition is under [`task/child/`](task/child/); separately running child
Workflow contracts are under [`workflow/child/`](workflow/child/).

The separation between owner logical output and exact-byte evidence belongs to
[transition action binding](actions/TransitionActionBinding/). Runtime admission,
reservation, pure CPN firing, and atomic commit belong to
[`WorkflowEngine`](../runtime/WorkflowEngine/).

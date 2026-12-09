# `projectkoios.workflow.sdk.workflow.child` architecture

> **Status:** unreleased architecture candidate.

## Responsibility

`projectkoios.workflow.sdk.workflow.child` owns consumer-facing contracts for a parent Workflow to create, correlate, observe, and receive terminal delivery from a separately compiled child Workflow run. It replaces the compound `task_workflow.child_run` path; no compatibility package or alias is part of the candidate.

A child Workflow retains its own execution-plan identity, flat CPN definition, initial marking, run identity, occurrences, attempts, history, effects, and terminal outcome. The parent plan contains only the exact child-plan binding and typed input and export declarations. Child topology is never copied into the parent CPN definition.

Creation admission is derived from the immutable source `Workflow`: its `TaskContentIdentity`, constructor boundary, method boundaries, and boundary port names. Runtime relations and observation queries retain the Workflow content identity separately from the compiled execution-plan identity. The obsolete `WorkflowDefinition`, port-declaration, and definition-revision records are not compatibility seams.

The SDK boundary declares immutable requests, commands, observations, relations, conflicts, and terminal delivery values plus deterministic correlation rules. A consuming host owns creator authority, persistence, dispatch, observation transport, reconciliation policy, and operation of the child run; those responsibilities are not required Workflow-library services.

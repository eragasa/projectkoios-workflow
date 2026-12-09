# `projectkoios.workflow.sdk.workflow` architecture

> **Status:** unreleased architecture candidate.

## Responsibility

`projectkoios.workflow.sdk.workflow` owns the `Workflow` execution-boundary source type. `Workflow` is a nominal subclass of `projectkoios.workflow.sdk.task.Task` and inherits its immutable mini-net and parent-local child Task mapping. It does not introduce a second composition model; its distinct meaning is that the compiler produces a separately persisted execution plan and child Workflows run through the runtime child-Workflow lifecycle.

A Workflow source object is not a running workflow. It contains no mutable marking, scheduler, repository, worker, effect handler, or child-run service. Workflow service validates and compiles the source into an immutable execution plan, then owns runs, occurrences, attempts, effects, persistence, restart, replay, reconciliation, and completion.

The compiled parent net is flat. Atomic child Task fragments may be namespaced into that flat net. A child `Workflow` remains a separate flat execution plan connected through a typed hierarchical binding. Runtime nesting is therefore distinct from compile-time fragment composition.

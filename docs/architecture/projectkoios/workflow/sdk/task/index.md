# `projectkoios.workflow.sdk.task` architecture

> **Status:** unreleased architecture candidate. This document authorizes no adoption, release, or deployment.

## Responsibility

`projectkoios.workflow.sdk.task` owns the Workflow-specific subclass of Mothership Task and its immutable boundary and composition records. It does not replace or duplicate the canonical Mothership Task family.

An SDK `Task` adds one bounded `CpnFragment`, static constructor and method boundary declarations, a parent-local immutable child Task mapping, connections, exports, and content identity. The Task source object is declarative and non-executable.

The package separates four concerns:

- boundary and port declarations describe the Task API-to-fragment contract;
- bindings and invocations supply values or request declared methods;
- references identify immutable authored endpoints or results;
- connections and exports describe parent-local composition edges.

A Task may be a leaf or composite. No separate leaf class exists. `Workflow(Task)` is the only nominal specialization and denotes a separately compiled and persisted execution boundary.

Task source state is immutable and acyclic. It cannot retain live engines, providers, SNAKES objects, arbitrary callables, mutable payload containers, or external resources.

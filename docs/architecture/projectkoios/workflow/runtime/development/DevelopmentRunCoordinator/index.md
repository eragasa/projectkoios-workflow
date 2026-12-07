# `DevelopmentRunCoordinator` architecture

> **Implemented source:** `projectkoios.workflow.runtime.development.coordinator.DevelopmentRunCoordinator`

## Responsibility

`DevelopmentRunCoordinator` is the single writer for the bounded deterministic development Workflow run. It loads the shared `WorkflowRuntimeRepository` event history, reconstructs canonical state, requests enabled bindings from `SnakesExecutionEngine`, applies Workflow's deterministic selection policy, and appends one state-bearing runtime event for each committed boundary.

For implementation and technical-review effects, it commits the effect request before dispatch and admits only an idempotently retained result. The implemented slice stops at `human_decision_required`; human-decision validation and admission remain deferred. It never mutates a Mothership Task, owns a Pi transcript, issues a human decision, or performs a protected operation.

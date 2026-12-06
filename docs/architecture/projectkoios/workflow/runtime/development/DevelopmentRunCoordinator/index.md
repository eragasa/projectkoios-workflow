# `DevelopmentRunCoordinator` architecture

> **Proposed source:** `projectkoios.workflow.runtime.development.DevelopmentRunCoordinator`

## Responsibility

`DevelopmentRunCoordinator` is the single writer for one iterative development Workflow run. It loads one canonical revision, requests enabled bindings from `SnakesExecutionEngine`, applies Workflow's deterministic selection policy, and atomically commits one canonical firing.

For architecture, implementation, or review effects, it commits the effect request before dispatch and admits only an idempotently retained result. When a human gate is required, it admits only an externally issued and validated `HumanDecisionReference`; a technical review cannot satisfy that gate. It never mutates a Mothership Task, owns a Pi transcript, issues a human decision, or performs a protected operation without the required separate authority.

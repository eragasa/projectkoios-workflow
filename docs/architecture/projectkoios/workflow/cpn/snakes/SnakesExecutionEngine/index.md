# `SnakesExecutionEngine` architecture

> **Proposed source:** `projectkoios.workflow.cpn.snakes.SnakesExecutionEngine`

## Responsibility

`SnakesExecutionEngine` is the narrow nominal runtime boundary around one ephemeral trusted SNAKES net. It accepts only a validated canonical definition and marking, reports canonical enabled bindings, fires one explicitly selected binding, and projects the canonical successor marking.

It does not select work, persist state, dispatch effects, evaluate unrestricted Python, load plugins, or expose the live SNAKES object. One instance is confined to one single-writer coordinator operation.

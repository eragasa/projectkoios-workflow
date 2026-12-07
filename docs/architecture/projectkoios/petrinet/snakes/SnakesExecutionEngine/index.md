# `SnakesExecutionEngine` architecture

> **Source:** `projectkoios.petrinet.snakes.engine.SnakesExecutionEngine`

## Responsibility

`SnakesExecutionEngine` is the narrow final service around one ephemeral trusted `snakes.nets.PetriNet`. It accepts only validated canonical `projectkoios.petrinet.cpn` definitions and markings, reports canonical enabled bindings, fires one explicitly selected binding, and converts the successor marking and occurrence audit into canonical CPN records.

It does not select work, persist state, dispatch effects, load plugins, ingest PNML, accept arbitrary Python source, expose live SNAKES values, or own Workflow scheduling. Each operation reconstructs and releases its own live net so restart depends only on canonical retained state.

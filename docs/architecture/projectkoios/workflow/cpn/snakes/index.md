# `projectkoios.workflow.cpn.snakes` architecture

> **Status: provisional architecture phase.** This boundary selects the target
> execution direction but does not authorize dependency adoption, release, or
> owner migration.

## Responsibility

The SNAKES adapter is the sole candidate production execution boundary for
cyclic colored-Petri-net semantics. It reconstructs one trusted in-memory
SNAKES net from a validated canonical definition, enumerates enabled modes,
applies one Workflow-selected mode, and projects the resulting marking back to
canonical Workflow values.

Workflow owns run identity, single-writer scheduling, durable markings, firing
history, effects, restart, and replay. SNAKES owns net semantics and in-memory
transition firing. Neither side may silently implement the other's authority.

The retained boundary contains canonical definitions, restricted expressions,
markings, selected bindings, and evidence. It never contains a live SNAKES
object, imported callable, plugin instance, pickle payload, or executable PNML.

The profile is trusted and closed:

- topology is supplied through reviewed canonical JSON or an equivalent
  validated in-memory record;
- token values use the Project Koios typed JSON boundary;
- guards and arc expressions use an explicitly allowed restricted expression
  grammar;
- arbitrary Python expressions, imports, plugins, dynamic classes, and
  callables are rejected;
- PNML input is not an untrusted ingestion format;
- pickle is prohibited; and
- one Workflow event loop is the sole writer for one net instance.

The central class boundary is [`SnakesExecutionEngine`](SnakesExecutionEngine/), which owns one ephemeral reconstruction and canonical firing projection per call.

The existing native colored-Petri-net package may remain temporarily as a canonical interchange validator and conformance oracle. It must not remain a second production firing engine.

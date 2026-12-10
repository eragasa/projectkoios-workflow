# `projectkoios.workflow.sdk.cpn` architecture

> **Status:** unreleased architecture candidate.

## Responsibility

`projectkoios.workflow.sdk.cpn` owns immutable authoring contracts for bounded colored-Petri-net fragments used by SDK Tasks. A Task is a mini CPN net: it retains one validated fragment, typed public entry and exit ports, stable semantic identities, and no live execution engine.

The package defines reusable colors, places, transitions, arcs, guards, inscriptions, expressions, ports, and fragment identities needed to describe a Task boundary. It does not own scheduling, mutable markings, enabled-binding search, transition firing, persistence, SNAKES adaptation, or durable runtime state. Those remain under the reusable `projectkoios.petrinet.cpn` model and Workflow service.

Task constructor and method boundaries refer to SDK CPN port identities. The Workflow compiler validates and lowers fragments into the canonical backend-independent CPN representation. Task fragments may be namespaced and composed into a parent flat definition. Child Workflows remain separately compiled plans and are never flattened into the parent.

Fragment templates may offer declared owner extension points, but immutable definition and marking values are never subclassed. Untrusted PNML, pickle, arbitrary imports, unrestricted expressions, caller globals, persisted live SNAKES objects, and arbitrary runtime callables are prohibited.

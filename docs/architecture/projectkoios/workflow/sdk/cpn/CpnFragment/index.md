# `projectkoios.workflow.sdk.cpn.CpnFragment` architecture

> **Status:** working public name for an unreleased candidate.

## Responsibility

`CpnFragment` is the immutable bounded CPN authoring value retained by one SDK `Task`. It contains the Task-local colors, places, transitions, arcs, expressions, entry ports, and exit ports required for compilation.

A fragment is a value, not a template, engine, marking, runtime net, or subclass extension point. Composition namespaces and lowers ordinary child Task fragments into a parent flat CPN definition. A child whose nominal type is `Workflow` remains a separate compiled execution boundary.

`CpnFragment` contains no Python callable, live SNAKES object, provider, repository, scheduler, mutable marking, or runtime authority.

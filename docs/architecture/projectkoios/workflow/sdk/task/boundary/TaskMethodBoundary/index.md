# `TaskMethodBoundary` architecture

> **Status:** unreleased architecture candidate.

## Responsibility

`TaskMethodBoundary` first declares one closed method-route enum value:

```text
TaskMethodRouteKind.PURE
TaskMethodRouteKind.EFFECTFUL
```

The enum is authoritative for compiler exhaustiveness. `PURE` and `EFFECTFUL`
are not annotations, hints, owner claims, or interchangeable implementation
styles. Every compiler and runtime branch must handle the selected value
explicitly and fail closed for an unknown value.

After route classification, the boundary declares one named Task request and
its terminal outcomes. It contains a request-port name, canonically ordered
argument-port declarations, the exact CPN transition that owns the route,
exactly one success-port declaration, a closed set of declared error ports, and
a contract version.

A child `Workflow` is not another route enum value. It is the only SDK Task
specialization and denotes a separately compiled execution boundary. Ordinary
Task methods remain `PURE` or `EFFECTFUL` even when their parent Task is
composite.

The boundary is not an invocation and contains no selected implementation.
Implementation operation names, revisions, manifests, supplied argument values,
runtime outcomes, and host details are selected or created after authoring and
therefore remain outside Task content identity.

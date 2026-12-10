# `projectkoios.workflow.sdk.task.boundary` architecture

> **Status:** unreleased architecture candidate.

## Responsibility

`projectkoios.workflow.sdk.task.boundary` owns immutable declarations that assign Task API meaning to CPN fragment ports.

A **boundary** is static Task authoring metadata. It declares names, ordering, payload contracts, route kind, and the CPN ports used for requests and terminal outcomes. It does not contain supplied values, authored calls, child-Task wiring, runtime results, callables, or engine state.

The package uses these terms with one meaning:

- **boundary**: a static constructor or method declaration;
- **port**: one declared input or terminal outcome within a boundary;
- **binding**: a value or immutable reference supplied separately to a declared input;
- **invocation**: an authored request to a declared method;
- **reference**: an immutable authored-result or fragment-port reference;
- **connection**: a parent-local composition edge between references.

`TaskConstructorBoundary` declares initial admission. `TaskMethodBoundary` declares a request port, ordered argument ports, one success port, and a closed set of declared error ports. A unit success still has a success port; it carries completion rather than a domain payload.

Boundary identities are derived only from their own declaration state. The enclosing Task content identity includes the boundary identities, so identity ownership is one-directional and non-circular.

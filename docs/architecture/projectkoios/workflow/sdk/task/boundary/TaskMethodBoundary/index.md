# `TaskMethodBoundary` architecture

> **Status:** unreleased architecture candidate.

## Responsibility

`TaskMethodBoundary` declares one named Task request and its terminal outcomes. It contains a request-port identity, canonically ordered argument-port declarations, the exact CPN transition that owns the route, exactly one success-port declaration, a closed set of declared error ports, a route kind, and a contract version.

The boundary is not an invocation and is not merely an exit boundary. An authored invocation is a separate value that targets this declaration. An immutable result reference identifies a declared terminal port; it is not the runtime result itself.

A payload result carries the declared payload contract. A unit result carries no domain payload but still uses an explicit success port so successful completion remains distinct from absence, failure, or infrastructure fault.

The boundary contains no Python method, bound receiver, supplied argument value, child connection, retained runtime outcome, or enclosing Task identity.

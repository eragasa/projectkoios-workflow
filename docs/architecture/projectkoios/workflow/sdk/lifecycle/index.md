# `projectkoios.workflow.sdk.lifecycle` architecture

> **Status:** implemented, verified, and unreleased `0.2.0a1` candidate.
> This document does not authorize execution, deployment, or owner adoption.

## Responsibility

The architecture begins with one closed enum on every SDK Task method boundary:

```text
TaskMethodRouteKind
├── PURE
└── EFFECTFUL
```

The enum classifies how Workflow may lower one declared method. It does not
classify the Mothership Task root, an owner Python function, a process, a
provider, or a child Workflow. A child `Workflow` remains a separately compiled
Task boundary rather than a third enum member.

`PURE` selects the existing deterministic `Firer` contract. `EFFECTFUL` selects
an immutable effectful-method descriptor, selection, plan binding, intent, and
outcome contract. Effectful methods never enter the pure `Firer` path.

This package owns only reusable immutable lifecycle values and deterministic
correlation rules. It does not own a generic `ExternalAction`, an
`ExternalLifecycleProvider`, live effect execution, persistence, dispatch,
scheduling, leases, worker authority, cancellation authority, or owner-domain
behavior. Hosts and owner integrations perform effects outside the Workflow
library and return exact correlated outcomes.

The target vocabulary distinguishes lexical names, runtime identifiers, and
content identities without creating one-field wrapper classes for every field.
Owning records validate their strings, prefixes, digests, payload contracts,
and correlation invariants directly. A generic identity base class is outside
Workflow authority and is not introduced here.

# `projectkoios.workflow.sdk.cpn` implementation

## Responsibility

Implement explicit frozen, slotted, typed records for Task-level CPN fragment authoring. The SDK records are a portable source contract, not a competing execution kernel. Workflow service adapts them into exact `projectkoios.petrinet.cpn` definition values only after complete validation.

A fragment closes over canonical color declarations, places, transitions, arcs, guards, inscriptions, bounded expressions, public ports, and a namespace-independent content identity. Public ports declare direction, payload contract, cardinality, and whether the port is a Task constructor argument, method argument, result, or declared error. Fragment identities derive from canonical Project Koios typed serialization rather than caller text or Python object identity.

Validation rejects unresolved references, duplicate identities, undeclared public ports, unsupported expressions, unbounded values, hidden imports, unstable ordering, weakened inherited ports, and mutable or executable objects. Template specialization may add only declared semantic deltas and must preserve inherited contracts.

The compiler assigns deterministic occurrence namespaces before composing atomic fragments. It then produces one immutable flat canonical CPN definition and one complete initial-marking contract. A child Workflow binding names a separate child plan and a parent control transition; the compiler must not copy the child definition into the parent.

```mermaid
flowchart TD
    S[SDK Task fragment records]
    V[Explicit fragment validation]
    N[Deterministic occurrence namespace]
    L[Workflow compiler lowering]
    C[Canonical projectkoios.petrinet.cpn definition]
    E[Restricted execution backend]

    S --> V
    V --> N
    N --> L
    L --> C
    C --> E
```

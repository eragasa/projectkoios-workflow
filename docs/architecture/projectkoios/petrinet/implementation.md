# `projectkoios.petrinet` implementation

## Responsibility

Implement the namespace as dependency-directed sibling packages.

```mermaid
flowchart LR
    C[projectkoios.petrinet.cpn<br/>canonical values]
    A[projectkoios.petrinet.snakes<br/>restricted adapter]
    S[projectkoios-snakes<br/>ephemeral runtime API]
    W[projectkoios.workflow]

    C --> A
    S --> A
    C --> W
    A --> W
```

`projectkoios.petrinet.cpn` has no SNAKES dependency. `projectkoios.petrinet.snakes` may depend on the exact optional `projectkoios-snakes` revision and the canonical CPN package. Workflow may depend on both but must not expose live SNAKES objects through retained or public Workflow records.

The former `projectkoios.workflow.petrinet.colored` implementation is retained only as historical migration input and a bounded conformance baseline. The move into `projectkoios.petrinet.cpn` preserves canonical JSON, identities, token multiplicity, validation behavior, and existing evidence while retiring the old imports without aliases.

```mermaid
flowchart TD
    L[Legacy workflow.petrinet.colored values]
    V[Canonical compatibility vectors]
    N[New projectkoios.petrinet.cpn values]
    A[Compatibility imports]
    E[Migration equivalence evidence]
    R[Later compatibility retirement]

    L --> V
    N --> V
    V --> E
    E --> A
    A --> R
```

Do not create a generic plugin loader, PNML ingestion service, pickle boundary, or arbitrary-expression facade. Every enabled external backend is explicit, exact-versioned, and selected through a reviewed package boundary.

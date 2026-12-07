# `projectkoios.workflow.cpn.composition` schematics

## Responsibility

```mermaid
flowchart LR
    A[Fragment A ports]
    B[Fragment B ports]
    C[Fragment C ports]
    T[Typed connections]
    P[Workflow CPN composer]
    D[Flat projectkoios.petrinet.cpn definition]
    E[Composition evidence and fragment map]

    A --> T
    B --> T
    C --> T
    T --> P
    P --> D
    P --> E
```

Internal identities are deterministically namespaced. Fragment input order cannot alter the resulting semantic definition identity.

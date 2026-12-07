# Architecture documentation schematics

> **Status: provisional architecture candidate.** The hierarchy below is a reviewable decomposition, not an accepted release layout.

## Responsibility

The documentation hierarchy mirrors candidate Python ownership while keeping reusable Petri-net semantics distinct from Workflow orchestration.

```mermaid
flowchart TD
    A[docs/architecture]
    P[projectkoios]
    PN[petrinet]
    CPN[cpn<br/>canonical closed CPN model]
    SN[snakes<br/>restricted SNAKES adapter]
    W[workflow<br/>durable control plane]
    SDK[sdk]
    COMP[compilation]
    WC[cpn<br/>Workflow composition boundary]
    REG[registry]
    RUN[runtime]
    PER[persistence]
    WRK[worker]
    SVC[service / api / visualization]

    A --> P
    P --> PN
    PN --> CPN
    PN --> SN
    P --> W
    W --> SDK
    W --> COMP
    W --> WC
    W --> REG
    W --> RUN
    W --> PER
    W --> WRK
    W --> SVC
```

At deeper levels, a package directory describes a cohesive candidate implementation concern and a class directory describes one proposed nominal contract.

```mermaid
flowchart LR
    I[index.md<br/>ownership and exclusions]
    S[schematics.md<br/>Mermaid relationships and flow]
    M[implementation.md<br/>mapping, migration, and gates]
    R[Architecture review]

    I --> R
    S --> R
    M --> R
```

Alternative physical packaging remains reviewable. Dependency, compatibility, deployment, licensing, and release evidence—not tree shape alone—determine final distribution boundaries.

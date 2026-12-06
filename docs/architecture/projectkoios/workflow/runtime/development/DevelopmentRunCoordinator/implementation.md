# `DevelopmentRunCoordinator` implementation

## Responsibility

Implement the coordinator as a final application service with nominal abstract base classes for the SNAKES engine, durable repository, deterministic selector, and external effect port. The repository compare-and-swap is the sole marking-write boundary.

The coordinator must make dispatch idempotency explicit: once a committed effect request exists, uncertainty cannot cause redispatch. Observation or reconciliation may retain a result for the original effect identity, and a separate invocation performs result admission.

Human-gate admission is a separate operation over an externally issued `HumanDecisionReference`. The coordinator validates the declared authority and scope through a nominal port, retains the reference idempotently, and selects an explicit gate-admission transition. It never derives the reference from technical review output.

The first implementation uses deterministic fake effects and one SQLite writer. Parallel external operations may run asynchronously, but every net mutation returns to this single writer. Distributed CPN locking, Pi integration, and production owner adapters remain excluded.

```mermaid
sequenceDiagram
    participant C as DevelopmentRunCoordinator
    participant S as projectkoios.petrinet.snakes
    participant R as DevelopmentRunRepository
    participant E as ExternalEffectPort

    C->>R: load exact revision
    C->>S: fire selected dispatch binding
    S-->>C: canonical successor and effect request
    C->>R: compare-and-swap commit
    C->>E: dispatch committed effect identity
    E-->>C: settled result
    C->>R: retain result idempotently
    C->>S: fire later admission binding
    S-->>C: canonical routed successor
    C->>R: compare-and-swap commit
```

# `HumanDecisionReference` implementation

## Responsibility

Implement the reference as a frozen bounded record with closed decision and authority domains supplied by the owning contract. Validation proves exact authority, scope, evidence identity, and source revision without executing an external decision maker.

Persistence stores the canonical reference and its admission firing separately from technical review evidence. Replay reconstructs the retained reference and gate token; it does not request another decision or reinterpret the retained decision.

A missing, stale, mismatched, revoked where revocation is supported, or unverifiable reference leaves the human gate unsatisfied. It cannot be converted into technical success, workflow completion, or protected-operation authorization.

```mermaid
flowchart TD
    H[Externally issued HumanDecisionReference]
    A[Validate issuing authority]
    S[Validate exact scope and source revision]
    E[Validate retained evidence identity]
    R[Retain reference idempotently]
    G[Explicit human-gate admission firing]
    F[Closed rejection; marking unchanged]

    H --> A
    A -->|valid| S
    A -->|invalid| F
    S -->|valid| E
    S -->|invalid| F
    E -->|valid| R
    E -->|invalid| F
    R --> G
```

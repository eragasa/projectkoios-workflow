# `HumanDecisionReference` implementation

> **Status: deferred; not implemented by the deterministic first slice.**

## Responsibility

A later separately reviewed slice may implement the reference as a frozen bounded record with closed decision and authority domains supplied by the owning contract. Validation must prove exact authority, scope, evidence identity, and source revision without executing an external decision maker.

When implemented, shared Workflow runtime history must store the canonical reference and its admission firing separately from technical review evidence. Replay must reconstruct the retained reference and gate token; it must not request another decision or reinterpret the retained decision.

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

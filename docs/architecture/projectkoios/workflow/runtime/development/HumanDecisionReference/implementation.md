# `HumanDecisionReference` implementation

## Responsibility

Implement the reference as a frozen bounded record with closed decision and authority domains supplied by the owning contract. Validation proves exact authority, scope, evidence identity, and source revision without executing an external decision maker.

Persistence stores the canonical reference and its admission firing separately from technical review evidence. Replay reconstructs the retained reference and gate token; it does not request another decision or reinterpret the retained decision.

A missing, stale, mismatched, revoked where revocation is supported, or unverifiable reference leaves the human gate unsatisfied. It cannot be converted into technical success, workflow completion, or protected-operation authorization.

# `projectkoios.workflow.execution.effectful.history` architecture

## Responsibility

The `history` module owns the closed generic event vocabulary and validation of
one complete append-only run-history prefix. It distinguishes admission,
routing commit, effectful occurrence selection, intent linkage, outcome
linkage, successful CPN commit, and terminal settlement.

History is the generic Workflow authority for compact correlation only. Owner
payloads, owner evidence bodies, provider state, credentials, reconciliation,
cancellation, and owner journals remain outside the event records.

`RunHistory` validates retained facts by a pure fold. It does not select a new
binding, invoke a canonical firer, query an owner, or mutate a repository.
[`WorkflowEffectfulReplay`](../replay/WorkflowEffectfulReplay/index.md) compares
deterministic refiring with retained commits outside the history fold.

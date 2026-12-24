# `WorkflowEffectfulOutcomeAdmission`

## Responsibility

`WorkflowEffectfulOutcomeAdmission` is the public Workflow-owned service for
linking one already-retained owner outcome into generic run history. It accepts
explicit evidence supplied by a separately authorized integration and preserves
all five existing SDK owner outcome kinds.

The service owns pure exact correlation validation, complete `HistoryEvent`
construction, generic compare-and-append, and bounded exact-head readback. It
does not load or discover owner evidence, classify owner state, call
`TaskMethodHost.prepare` or `start`, reconcile, cancel, mutate a provider, or
perform an effect.

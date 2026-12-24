# `WorkflowEffectfulOutcomeAdmission` implementation

## Responsibility

`validate` requires the exact admitted `WorkflowEffectfulPlan`, the exact
compiler-owned binding object, a run history whose current head is the pending
`IntentLinked`, the exact owner-retained intent, and one owner-retained outcome.
It invokes the existing pure SDK outcome validator and returns only the compact
`OutcomeLinked` body. No repository or owner method is called.

`admit` delegates validation, then uses the shared history appender to construct
the complete event with the caller history key, next sequence, exact predecessor,
closed event kind, and derived event key. An exhausted retained prefix fails
before compare-and-append. Direct append status is preserved. Readback trusts
only the proposal as the current head; later neighboring events
produce no trusted history result.

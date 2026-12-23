# `WorkflowEffectfulScheduler` implementation

## Responsibility

The closed `execute()` method validates exact nominal inputs and delegates one
observation to `WorkflowSequentialSchedulingKernel`. Every returned decision
preserves canonical enablement evidence. Decisions reached after successful
enablement also preserve selection evidence, including selection failures;
enablement failures have no retained selection result.

Task classification returns the exact binding object retained by
`WorkflowEffectfulPlan`; routing classification requires the transition to be
in the compiler-emitted routing inventory. An absent Task binding therefore
fails route coverage during plan construction instead of becoming routing.
Structured failure codes preserve the
existing pure scheduler's enablement and selection vocabulary without importing
or instantiating pure plan, executor, or replay classes.

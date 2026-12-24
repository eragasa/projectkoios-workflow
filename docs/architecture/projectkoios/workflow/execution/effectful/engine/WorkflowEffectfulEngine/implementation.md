# `WorkflowEffectfulEngine` implementation

## Responsibility

The class validates exact host coverage before touching run history. Admission
binds the run, compiler closure, root plan, canonical CPN definition, initial
marking, repository authority, terminal places, and transition limit. Every
later call must supply the same authorities.

After replay, the current CPN marking is the only scheduling truth. Empty
selection produces completed, quiescent, or deadlocked settlement. If a binding
is still selected at the exact transition bound, transition-limit settlement is
committed without firing or owner access. Routing uses the canonical firer.
Effectful work retains occurrence, intent, and outcome links in order.

Preparation produces one `TaskMethodPreparationResult`. The engine first links
its exact retained intent. It calls the final authorization adapter only for a
directly appended link and pristine registration. Only a fresh `ADMITTED`
result reaches the sole public `TaskMethodHost.start` call. Adapter exceptions,
substitution, stale or denied grants, owner uncertainty, idempotent linkage, and
restart all produce zero starts.

```mermaid
stateDiagram-v2
    [*] --> Loaded
    Loaded --> Settled: empty selection
    Loaded --> RoutingCommitted: routing selected
    Loaded --> OccurrenceSelected: effectful selected
    OccurrenceSelected --> IntentLinked: prepare then append
    IntentLinked --> Waiting: restart, non-pristine, or no current grant
    IntentLinked --> OutcomeLinked: direct append plus pristine plus admitted
    OutcomeLinked --> Paused: non-success
    OutcomeLinked --> SuccessCommitted: SUCCEEDED refires
```

The test host and authorization adapter only construct immutable records in
memory. That evidence does not authorize an operation-owner effect.

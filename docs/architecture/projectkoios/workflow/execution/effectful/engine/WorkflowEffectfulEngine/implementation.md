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

```mermaid
stateDiagram-v2
    [*] --> Loaded
    Loaded --> Settled: empty selection
    Loaded --> RoutingCommitted: routing selected
    Loaded --> OccurrenceSelected: effectful selected
    OccurrenceSelected --> IntentLinked: prepare then append
    IntentLinked --> Waiting: restart or possible-entry interruption
    IntentLinked --> OutcomeLinked: same-call start returns
    OutcomeLinked --> Paused: non-success
    OutcomeLinked --> SuccessCommitted: SUCCEEDED refires
```

The test host only constructs immutable records in memory. That evidence does
not authorize any operation-owner effect.

# `projectkoios.workflow.cpn` schematics

## Responsibility

```text
canonical definition + canonical marking
                 │
                 ▼
      restricted-profile validation
                 │
                 ▼
 reconstruct ephemeral SNAKES net
                 │
                 ▼
 enumerate modes → Workflow selects → SNAKES fires
                                      │
                                      ▼
                 canonical binding + successor marking
                                      │
                                      ▼
                         atomic Workflow commit
```

For external work, a committed dispatch firing creates a durable effect request. The effect runs outside SNAKES, and a later admission firing consumes the retained result. Replay re-admits retained results and never repeats completed effects.

See the [restricted SNAKES class and data-flow model](snakes/schematics.md).

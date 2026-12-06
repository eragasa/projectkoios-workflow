# `ColoredPetriNetBindingSelector` implementation

## Responsibility

Reject directives naming a stale definition, marking, enablement result, transition, or binding. Default selection uses declared priority and canonical binding order; import order and incidental tuple order must not influence it.

```mermaid
sequenceDiagram
    participant W as Workflow coordinator
    participant S as ColoredPetriNetBindingSelector
    participant E as Complete enablement result

    W->>S: select(enablement, optional directive)
    S->>E: verify identity closure and completeness
    S->>S: apply priority and canonical order
    S-->>W: selected binding plus selection evidence
```

Workflow persists the returned selection evidence. During replay, Workflow consumes that retained evidence and does not ask the evaluator to select again against a later environment.

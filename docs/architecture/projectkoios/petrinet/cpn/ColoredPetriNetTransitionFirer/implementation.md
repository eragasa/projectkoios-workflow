# `ColoredPetriNetTransitionFirer` implementation

## Responsibility

Implement the native reference firer as a pure operation with closed success and failure records. Revalidate the selected binding against the exact predecessor, including read and inhibitor conditions, before producing outputs. Reject stale, substituted, missing, extra, or mistyped external variables.

```mermaid
sequenceDiagram
    participant C as Conformance caller
    participant F as ColoredPetriNetTransitionFirer
    participant V as Canonical validators

    C->>F: fire(definition, predecessor, binding, external output)
    F->>V: validate identities, occurrences, and types
    V-->>F: accepted or closed failure
    F->>F: consume, retain, confirm absence, produce
    F-->>C: successor marking and firing audit
```

The Workflow runtime commits firing evidence and the successor marking through one compare-and-swap transaction. The firer performs no persistence, scheduling, effect dispatch, or retry and is not a hidden fallback for SNAKES production firing.

# `WorkflowEffectfulRunResult` schematics

## Responsibility

The result partition prevents repository and engine failures from becoming
operation-owner classifications.

```mermaid
flowchart TD
    R[WorkflowEffectfulRunResult] --> S[SETTLED]
    R --> P[PROGRESSED]
    R --> O[PAUSED exact owner outcome]
    R --> W[WAITING FOR OWNER EVIDENCE]
    R --> C[HISTORY CONFLICT]
    R --> I[REPOSITORY INDETERMINATE]
    R --> X[INCOMPATIBLE]
    R --> T[TECHNICAL ERROR]
    O --> K[Five-value SDK outcome kind unchanged]
    C --> F[Failure reference only]
    I --> F
    X --> F
    T --> F
```

Only `PAUSED` carries an owner outcome. None of the technical branches implies
whether an external effect occurred.

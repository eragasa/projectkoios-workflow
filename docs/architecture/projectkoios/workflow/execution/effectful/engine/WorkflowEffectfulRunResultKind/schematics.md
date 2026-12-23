# `WorkflowEffectfulRunResultKind` schematics

## Responsibility

The classification preserves the boundary between Workflow coordination and
operation-owner state. Settled and progressed values describe generic Workflow
state, while paused preserves one exact owner classification. Waiting and
technical failure values make no claim about whether an external effect
occurred.

```mermaid
flowchart TD
    C[Engine call] --> S[SETTLED]
    C --> P[PROGRESSED]
    C --> O[PAUSED]
    C --> W[WAITING FOR OWNER EVIDENCE]
    C --> H[HISTORY CONFLICT]
    C --> R[REPOSITORY INDETERMINATE]
    C --> I[INCOMPATIBLE]
    C --> T[TECHNICAL ERROR]
    O --> E[Exact SDK non-success outcome]
    H --> N[No owner-state claim]
    R --> N
    I --> N
    T --> N
```

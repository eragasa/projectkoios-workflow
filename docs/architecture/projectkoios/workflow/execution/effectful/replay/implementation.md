# Effectful replay implementation

## Responsibility

`src/python/projectkoios/workflow/execution/effectful/replay.py` folds the
verified `RunHistory` while independently repeating scheduler observations and
CPN firing. Occurrence identities are re-derived from selected binding state,
marking, revision, and ordinal. Intent commitments and attempt identities are
re-derived from owner-retained intent inputs and the generic authorization
reference.

Outcome records are loaded by their opaque references and validated through the
existing plan-bound Workflow functions. A linked success derives the versioned
success-admission identity, validates the exact owner outcome, and refires the
selected transition. Replay compares the firing result identity and successor
marking to retained generic evidence.

```mermaid
flowchart TD
    H[RunHistory] --> A[Validate admission]
    A --> S[Repeat scheduler observation]
    S --> R[Refire routing]
    S --> O[Re-derive occurrence]
    O --> I[Load and reconstruct intent]
    I --> U[Load and validate outcome]
    U --> C[Re-admit and refire success]
    R --> P[Replay state projection]
    C --> P
```

The implementation calls no host preparation, start, reconciliation,
cancellation, or repository append operation.

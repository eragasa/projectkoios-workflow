# `InputMaterializer` schematics

## Responsibility

```mermaid
flowchart LR
    PLAN[Admitted plan]
    MARK[Current marking]
    BIND[BindingState and exact plan-owned implementation]
    AUTH[Occurrence, ordinal, authorization reference]
    MAT[InputMaterializer]
    PAY[Ordered WorkflowInlinePayload tuple]
    WIT[InputWitness tuple]
    COM[RequestCommitment]
    ATT[Attempt identity]

    PLAN --> MAT
    MARK --> MAT
    BIND --> MAT
    AUTH --> MAT
    MAT --> PAY
    PAY --> WIT
    WIT --> COM
    COM --> ATT
```

The attempt identity appears only after bounded payloads have produced compact witnesses and a request commitment.

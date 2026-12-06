# `HumanDecisionReference` schematics

## Responsibility

```mermaid
classDiagram
    class HumanDecisionReference {
        +authority_identity
        +scope_identity
        +decision_value
        +evidence_identity
        +source_revision
    }
    class TechnicalReviewResult {
        +technical_outcome
        +review_route
    }
    class HumanDecisionAdmission {
        +validate_authority()
        +validate_scope()
        +admit_reference()
    }
    class DevelopmentWorkflowRun {
        +required_gate_identity
    }

    TechnicalReviewResult ..> HumanDecisionReference : cannot satisfy
    HumanDecisionReference --> HumanDecisionAdmission : validated by
    HumanDecisionAdmission --> DevelopmentWorkflowRun : supplies required gate token
```

Technical review and human decision evidence remain distinct tokens with distinct authorities and replay histories.

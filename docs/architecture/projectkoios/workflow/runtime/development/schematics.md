# `projectkoios.workflow.runtime.development` schematics

## Responsibility

The class model keeps Mothership Task definitions separate from Workflow-owned
occurrences, effects, artifacts, and reviews.

```mermaid
classDiagram
    class MothershipTaskReference {
        +document_identity
        +document_version
        +task_identity
        +canonical_sha256
    }
    class DevelopmentWorkflowRun {
        +run_identity
        +current_marking_revision
        +completion_state
    }
    class DevelopmentPhaseOccurrence {
        +occurrence_identity
        +phase
        +slice_identity
        +iteration
        +attempt
    }
    class ArchitectureArtifactSet {
        +class_model
        +data_flow_model
        +interface_contracts
        +persistence_model
        +acceptance_model
    }
    class RepositoryArtifactReference {
        +repository_identity
        +revision
        +relative_path
        +sha256
        +role
    }
    class ExternalEffectRequest {
        +effect_identity
        +occurrence_identity
        +input_references
    }
    class ExternalEffectResult {
        +effect_identity
        +result_identity
        +artifact_references
    }
    class TechnicalReviewResult {
        +review_identity
        +technical_outcome
        +review_route
        +finding_references
    }
    class HumanDecisionReference {
        +authority_identity
        +scope_identity
        +decision_value
        +evidence_identity
        +source_revision
    }
    class SnakesDevelopmentNet {
        +definition_identity
        +marking
    }
    class DevelopmentRunCoordinator {
        +advance()
        +admit_effect_result()
        +admit_review_result()
        +admit_human_decision()
    }
    class DevelopmentRunRepository {
        <<abstract>>
        +load()
        +commit_firing()
        +retain_effect_result()
        +retain_human_decision()
    }
    class ExternalEffectPort {
        <<abstract>>
        +dispatch()
        +observe()
    }

    MothershipTaskReference "1" --> "many" DevelopmentPhaseOccurrence : repeated occurrence of
    DevelopmentWorkflowRun "1" *-- "many" DevelopmentPhaseOccurrence
    DevelopmentWorkflowRun "1" *-- "1" SnakesDevelopmentNet
    DevelopmentPhaseOccurrence --> ExternalEffectRequest
    ExternalEffectRequest --> ExternalEffectResult
    ExternalEffectResult --> RepositoryArtifactReference
    ArchitectureArtifactSet *-- RepositoryArtifactReference
    DevelopmentPhaseOccurrence --> TechnicalReviewResult
    TechnicalReviewResult ..> HumanDecisionReference : cannot satisfy
    HumanDecisionReference --> DevelopmentWorkflowRun : admitted gate evidence
    DevelopmentRunCoordinator --> SnakesDevelopmentNet
    DevelopmentRunCoordinator --> DevelopmentRunRepository
    DevelopmentRunCoordinator --> ExternalEffectPort
```

The control flow is cyclic even though the Mothership Task graph remains
acyclic and non-executable.

```mermaid
flowchart TD
    A[Architecture occurrence]
    S[Exploratory implementation occurrence]
    AR[Architecture review occurrence]
    G{Architecture evidence complete?}
    AG{Architecture human gate required?}
    AHD[Admit architecture HumanDecisionReference]
    SA[Production-slice architecture occurrence]
    I[Production implementation occurrence]
    IR[Slice review occurrence]
    SG{Slice human gate required?}
    SHD[Admit slice HumanDecisionReference]
    N{More slices?}
    RA[Refactor architecture occurrence]
    RI[Refactor implementation occurrence]
    RR[Refactor review occurrence]
    RG{Refactor human gate required?}
    RHD[Admit refactor HumanDecisionReference]
    C{Completion predicate satisfied?}
    CG{Completion human gate required?}
    CHD[Admit completion HumanDecisionReference]
    T[Terminal marking]

    A --> S
    S --> AR
    AR -->|architecture finding| A
    AR -->|spike finding| S
    AR -->|inconclusive evidence| AR
    AR -->|no blocking finding| G
    G -->|no| A
    G -->|yes| AG
    AG -->|no| SA
    AG -->|yes| AHD
    AHD --> SA
    SA --> I
    I --> IR
    IR -->|design finding| SA
    IR -->|implementation finding| I
    IR -->|inconclusive evidence| IR
    IR -->|no blocking finding| SG
    SG -->|no| N
    SG -->|yes| SHD
    SHD --> N
    N -->|yes| SA
    N -->|no, refactor needed| RA
    N -->|no refactor| C
    RA --> RI
    RI --> RR
    RR -->|design finding| RA
    RR -->|implementation finding| RI
    RR -->|inconclusive evidence| RR
    RR -->|no blocking finding| RG
    RG -->|no| C
    RG -->|yes| RHD
    RHD --> C
    C -->|no| RA
    C -->|yes| CG
    CG -->|no| T
    CG -->|yes| CHD
    CHD --> T
```

External work is dispatched between committed net firings. A dispatch firing
creates a durable effect request token. An admission firing consumes a retained
result or review token. Restart and replay never repeat a retained external
operation.

```mermaid
sequenceDiagram
    participant C as DevelopmentRunCoordinator
    participant R as Durable repository
    participant N as SNAKES net
    participant E as External effect adapter

    C->>R: load canonical definition and marking revision
    C->>N: reconstruct and select dispatch binding
    N-->>C: canonical successor with effect request
    C->>R: atomically commit firing and effect request
    C->>E: dispatch retained effect identity
    E-->>C: settled result and artifact references
    C->>R: retain result idempotently
    C->>N: reconstruct and select admission binding
    N-->>C: canonical successor with routed phase token
    C->>R: atomically commit admission firing
```

Human decisions enter through a separate authority and admission path:

```mermaid
sequenceDiagram
    participant H as Human decision authority
    participant C as DevelopmentRunCoordinator
    participant R as Durable repository
    participant N as SNAKES net

    H-->>C: externally issued HumanDecisionReference
    C->>R: validate and retain reference idempotently
    C->>N: select explicit human-gate admission binding
    N-->>C: successor marking with admitted gate token
    C->>R: atomically commit gate-admission firing
```

Workflow never asks technical review to manufacture this reference and never infers it from a no-blocking-finding outcome.

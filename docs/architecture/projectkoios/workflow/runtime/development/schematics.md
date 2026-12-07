# `projectkoios.workflow.runtime.development` schematics

## Responsibility

Show the implemented bounded development candidate, its shared runtime-history
boundary, and the separation from deferred target architecture.

## Implemented candidate model

The implemented class model keeps immutable Mothership Task authority separate
from Workflow-owned runtime state and reuses the shared runtime event history.

```mermaid
classDiagram
    class MothershipTaskReference {
        +document_identity
        +document_version
        +task_identity
        +canonical_sha256
    }
    class DevelopmentRunState {
        +run_identity
        +initial_marking
        +current_marking
        +requests
        +results
        +firings
        +revision
    }
    class DevelopmentEffectRequest {
        +identity
        +kind
        +attempt
        +dispatch_transition_identifier
    }
    class DevelopmentEffectResult {
        +identity
        +request_identity
        +outcome
    }
    class DevelopmentFiringRecord {
        +transition_identifier
        +predecessor_marking_identifier
        +successor_marking
    }
    class DeterministicDevelopmentTaskNet {
        +definition
        +initial_marking()
        +phase()
    }
    class DevelopmentRunCoordinator {
        +start()
        +advance()
        +settle_effect()
        +replay()
    }
    class WorkflowRuntimeRepository {
        +load()
        +append()
    }
    class WorkflowRuntimeStateSnapshot {
        +schema_identity
        +content_identity
        +canonical_json
    }
    class DevelopmentEffectPort {
        <<abstract>>
        +observe()
        +dispatch()
    }
    class DevelopmentCpnEngine {
        <<abstract>>
        +enabled_bindings()
        +fire()
    }
    class SnakesDevelopmentCpnEngine

    DevelopmentRunState *-- MothershipTaskReference
    DevelopmentRunState *-- DevelopmentEffectRequest
    DevelopmentRunState *-- DevelopmentEffectResult
    DevelopmentRunState *-- DevelopmentFiringRecord
    WorkflowRuntimeStateSnapshot --> DevelopmentRunState : canonical typed JSON
    DevelopmentRunCoordinator --> DeterministicDevelopmentTaskNet
    DevelopmentRunCoordinator --> WorkflowRuntimeRepository
    DevelopmentRunCoordinator --> DevelopmentEffectPort
    DevelopmentRunCoordinator --> DevelopmentCpnEngine
    DevelopmentCpnEngine <|-- SnakesDevelopmentCpnEngine
```

## Implemented control flow

The Mothership Task remains acyclic and non-executable. Iteration belongs to the
Workflow marking and retained runtime history.

```mermaid
flowchart TD
    I1[Implementation attempt 1]
    IR1[Retained implementation result 1]
    R1[Technical review attempt 1]
    RR1[CHANGES_REQUIRED]
    I2[Implementation attempt 2]
    IR2[Retained implementation result 2]
    R2[Technical review attempt 2]
    RR2[NO_BLOCKING_FINDINGS]
    H[Human decision required]

    I1 --> IR1
    IR1 --> R1
    R1 --> RR1
    RR1 --> I2
    I2 --> IR2
    IR2 --> R2
    R2 --> RR2
    RR2 --> H
```

Technical review never supplies the missing human decision. There is no outgoing
human-decision admission transition in the implemented net.

## Durable effect boundary

```mermaid
sequenceDiagram
    participant C as DevelopmentRunCoordinator
    participant H as WorkflowRuntimeRepository
    participant N as SnakesExecutionEngine
    participant E as DevelopmentEffectPort

    C->>H: load verified event history
    C->>N: fire dispatch transition
    N-->>C: canonical successor marking
    C->>H: append request and successor snapshot
    H-->>C: committed
    C->>E: observe exact request
    alt result absent
        C->>E: idempotent dispatch
    end
    E-->>C: exact effect result
    C->>H: append result snapshot with unchanged marking
    C->>N: fire admission transition
    C->>H: append successor snapshot
```

A process may stop after any append. Restart loads the latest state-bearing
event. Replay uses retained firings and never invokes the effect port.

## Deferred target architecture

The broader architecture-discovery, production-slice, refactoring, multiple
human-gate, and completion cycles remain target architecture rather than
implemented behavior. They are specified by the deterministic 31-firing vector
and require separate implementation and review. The current slice must not be
reported as evidence for those deferred phases or for production adapters.

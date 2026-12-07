# `projectkoios.workflow.runtime.development` implementation

> **Status: deterministic candidate implemented and locally validated.** No
> production adapter, human-decision admission, release, or deployment is
> authorized.

## Responsibility

The first task-automation consumer runs one immutable Mothership Task reference
through a fixed canonical CPN using the restricted `SnakesExecutionEngine` and
a single-writer `DevelopmentRunCoordinator`.

The implemented route is intentionally bounded:

1. dispatch and admit implementation attempt one;
2. dispatch and admit technical review `CHANGES_REQUIRED`;
3. dispatch and admit implementation attempt two;
4. dispatch and admit technical review `NO_BLOCKING_FINDINGS`; and
5. stop at `human_decision_required` without issuing or inferring a decision.

The CPN has five transitions. The complete route contains eight firings because
implementation and review dispatch/admission pairs repeat for two attempts.
The larger architecture, slice, refactor, and completion route remains deferred
under
[`20261206c-deterministic-development-cycle-vectors`](../../../../../tasks/tech_debt/projectkoios/workflow/runtime/development/20261206c-deterministic-development-cycle-vectors.md).

```mermaid
flowchart LR
    I1[implementation_ready:1]
    IW1[implementation_waiting:1]
    R1[review_ready:1]
    RW1[review_waiting:1]
    I2[implementation_ready:2]
    IW2[implementation_waiting:2]
    R2[review_ready:2]
    RW2[review_waiting:2]
    H[human_decision_required:2]

    I1 -->|dispatch implementation| IW1
    IW1 -->|admit completed result| R1
    R1 -->|dispatch technical review| RW1
    RW1 -->|admit CHANGES_REQUIRED| I2
    I2 -->|dispatch implementation| IW2
    IW2 -->|admit completed result| R2
    R2 -->|dispatch technical review| RW2
    RW2 -->|admit NO_BLOCKING_FINDINGS| H
```

## Shared runtime history

The development slice does not define a development-specific repository or
state store. It extends the existing authoritative `WorkflowRuntimeRepository`
event chain:

- runtime-event v1 remains the unchanged payload-free legacy representation;
- runtime-event v2 retains one `WorkflowRuntimeStateSnapshot` through standard
  Project Koios typed JSON;
- each development event retains the complete canonical `DevelopmentRunState`;
- runtime revision compare-and-append remains the sole durable write boundary;
- restart decodes the latest state-bearing event and validates the complete
  deterministic route prefix;
- ordinary operations semantically re-fire retained history before pending
  effect access; and
- explicit replay re-fires retained canonical history without invoking effects.

```mermaid
sequenceDiagram
    participant T as Restart test harness
    participant C as DevelopmentRunCoordinator
    participant H as WorkflowRuntimeRepository
    participant S as SnakesExecutionEngine
    participant E as Deterministic effect port

    T->>C: advance(run)
    C->>H: load verified runtime history
    C->>S: semantically re-fire retained history
    S-->>C: exact retained head verified
    C->>S: fire selected dispatch transition
    S-->>C: canonical successor marking
    C->>H: append state-bearing transition event
    C-->>T: dispatch committed
    T->>C: settle_effect(run)
    C->>H: load committed request
    C->>S: semantically re-fire retained history
    S-->>C: pending request state verified
    C->>E: observe exact request identity
    alt no external result exists
        C->>E: idempotent dispatch
    end
    E-->>C: exact retained result
    C->>H: append state-bearing result event
    T->>C: advance(run)
    C->>S: fire result-admission transition
    C->>H: append state-bearing transition event
```

The dispatch firing is durable before external invocation. If the external
effect completes but result-event append conflicts, a fresh coordinator first
observes the exact effect identity and retains the existing result rather than
blindly dispatching again.

## Retained candidate state

The complete state snapshot retains:

- immutable Mothership Task document, version, Task identity, and canonical
  digest;
- Workflow run identity;
- canonical initial and current `CpnMarking` values through `CpnMarkingState`;
- exact implementation and technical-review requests;
- retained effect results;
- ordered firing records with predecessor and successor markings; and
- the revision equal to retained firings plus retained results.

Candidate state uses standard Project Koios typed JSON and rejects pickle.
Runtime-event v2 binds its declared revision schema to the decoded event schema
and verifies both the outer event content and nested state content digests.

## Exclusions

This candidate does not:

- dispatch Pi sessions;
- inspect or mutate Git repositories;
- retain transcripts or implementation artifacts;
- admit a human decision;
- deliver a child Workflow terminal result;
- authorize a protected operation;
- provide a scheduler, queue, daemon, or parallel net writer;
- establish production SNAKES adoption; or
- complete the deferred 31-firing development-cycle vector.

Validation-boilerplate cleanup is also deferred. No local reflection framework,
validator registry, metaclass, or new validation dependency is introduced.

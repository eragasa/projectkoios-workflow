# `projectkoios.workflow.runtime.development` implementation

> **Status: architecture phase; no production adapter or release authorization.**

## Responsibility

Implement the first development-cycle slice as one trusted flat SNAKES net through `projectkoios.petrinet.snakes` and one single-writer Workflow coordinator. Do not introduce a parallel phase state machine beside the net.

```mermaid
flowchart TD
    C[Canonical development CPN definition]
    M[Durable marking revision]
    S[projectkoios.petrinet.snakes]
    F[One selected firing]
    R[Atomic Workflow commit]
    E[Optional external effect]
    A[Later result-admission firing]

    C --> S
    M --> S
    S --> F
    F --> R
    R --> E
    E --> A
    A --> S
```

The first deterministic slice binds exact Mothership Task references and proves
this route:

1. architecture attempt one produces incomplete architecture evidence;
2. review routes back to architecture;
3. architecture attempt two satisfies the architecture gate;
4. production implementation attempt one receives an implementation finding;
5. review routes back to implementation;
6. implementation attempt two receives a no-blocking-finding technical review;
7. any required slice and completion `HumanDecisionReference` values are admitted through separate gates;
8. one refactor architecture/implementation/review cycle completes; and
9. the run reaches one terminal marking.

All external operations use deterministic fake adapters in the first slice.
The validation must stop and restart after every firing and at every retained
but unadmitted effect boundary. Replay must reconstruct the same terminal
marking without invoking an external adapter again.

The retained records must distinguish:

- Mothership Task reference;
- Workflow run;
- phase occurrence;
- retry attempt;
- external effect request and result;
- repository artifact reference;
- technical review result and route;
- independently issued human decision reference and gate admission;
- selected SNAKES transition binding; and
- predecessor and successor marking revisions.

The first slice does not add a mutable Task state to Mothership, create cyclic
Task dependency edges, dispatch Pi sessions, mutate an owner repository,
authorize Git operations, issue or infer human decisions, or define production acceptance authority.

After deterministic restart/replay evidence passes, a separately reviewed
Bootstrap adapter may implement the external effect port with Pi sessions. The
adapter may display and dispatch Workflow work but must not own the net marking,
effect ledger, or completion decision.

```mermaid
sequenceDiagram
    participant T as Restart test harness
    participant C as DevelopmentRunCoordinator
    participant P as SQLite persistence
    participant E as Deterministic fake effect

    loop after every committed firing
        T->>C: advance one firing
        C->>P: commit firing and marking revision
        T->>C: terminate process
        T->>C: reconstruct fresh coordinator
        C->>P: load canonical state
    end
    Note over C,E: retained results are admitted without reinvoking effects
```

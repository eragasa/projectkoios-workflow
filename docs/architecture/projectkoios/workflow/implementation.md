# `projectkoios.workflow` implementation

> **Status: provisional architecture iteration 2.** This file describes target
> boundaries and evidence gates; it is not an implementation or migration
> authorization.

## Responsibility

The implementation separates a standard-library SDK surface, reusable Petri-net packages, and Workflow service internals. The SDK owns frozen records, nominal ABCs, and validating template methods. `projectkoios.petrinet.cpn` owns canonical CPN values, `projectkoios.petrinet.snakes` owns the optional restricted SNAKES adapter, and Workflow service internals own compilation, deployment linking, runtime coordination, persistence, single-writer scheduling, and transports.

```mermaid
flowchart TD
    SDK[Workflow SDK contracts]
    CPN[projectkoios.petrinet.cpn]
    SN[projectkoios.petrinet.snakes]
    COMP[Workflow compilation and composition]
    RUN[Workflow single-writer runtime]
    DB[Workflow persistence and replay]

    SDK --> COMP
    CPN --> COMP
    COMP --> RUN
    CPN --> SN
    SN --> RUN
    CPN --> RUN
    RUN --> DB
```

The central iteration-2 distinction is between Mothership Task definition and Workflow execution projection:

- a Mothership Task definition is immutable non-executable declarative state and remains authoritative for objective, inputs, outputs, acceptance, and non-goals;
- a Workflow execution-role definition references the exact Mothership Task revision when applicable and retains only execution contracts, routes, and composition;
- a Task occurrence is one run-scoped execution of that referenced work;
- a pure atomic route is executed through an SDK `Firer`;
- an effectful atomic route is executed through a separately reviewed lifecycle handler;
- a workflow-backed route creates a distinct child Workflow run; and
- actions, events, lifecycle commands, CPN transitions, handlers, and providers remain separate types.

The target source boundary uses nominal runtime-enforced interfaces. The exact future API remains gated on two owner shapes; it is not added retroactively to SDK `0.1.0a1`. A validating Workflow source base may construct a closed immutable execution-role definition through non-overridable template behavior, but it must not redefine Mothership Task semantics, execute work, inspect markings, discover providers, or own a run.

## Owner evidence

Simulations demonstrates provider specialization without workflow-topology
duplication: `PwDftScfHandlerTask` retains common correlation,
`QePwDftScfTask` and `VaspPwDftScfTask` retain backend-specific resources, and
separate handlers produce common SCF events for one calculator-neutral
lifecycle. The generic architecture must preserve that split without storing
paths, executables, pseudopotentials, execution requests, or live handlers in a
plan.

`ksdft2effmass/experiments/` demonstrates typed deterministic numerical Actions,
composite workflows, refinement families, and potential fan-out/fan-in. The
retained single-band Fourier-reduction experiment is the preferred independent
pure owner fixture after a clean revision is pinned. Task extraction is
justified only by reuse, durable evidence, replay, authority, failure isolation,
or scheduling. Private numerical helpers remain ordinary owner implementation.

## Compilation and execution boundaries

Each Workflow retains one flat plan containing an exact `projectkoios.petrinet.cpn` definition and run-scoped canonical marking revisions. The `projectkoios.petrinet.snakes` adapter reconstructs an ephemeral executable net from those values; no live SNAKES object crosses the persistence or SDK boundary. A workflow-backed Task retains an exact child definition/plan reference and route contract; it does not inline the child graph. Runtime creates the child Workflow run, correlates it with the parent Task invocation, and delivers only an admitted terminal export to the parent transition. Parent and child commits remain separate.

```mermaid
sequenceDiagram
    participant R as Workflow runtime
    participant C as projectkoios.petrinet.cpn
    participant S as projectkoios.petrinet.snakes
    participant P as Workflow persistence

    R->>C: load and validate canonical definition and marking
    R->>S: enumerate or fire exact selected binding
    S-->>R: canonical binding and successor evidence
    R->>C: validate projected result
    R->>P: compare-and-swap commit marking and firing
```

The first iterative-development implementation is a deterministic fake-effect slice of the [development runtime](runtime/development/). It must prove cyclic architecture and implementation review routing, SQLite restart, and replay without external reinvocation before a Pi adapter is considered.

Plans and deployment bindings retain only bounded immutable descriptors and
identities. Live owner objects and implementations stay in isolated owner or
worker processes. Compact Workflow state retains identities and admitted
evidence references, never owner payload bodies or private locators.

The implemented `ExperimentalWorkflowPureAction*` chain is the candidate pure
atomic Task executor. Its names, identities, schemas, canonical bytes, and
rejection behavior remain unchanged until a separately accepted compatibility
migration introduces supported pure-Task terminology.

## Modular-monolith direction

Iteration 2 first targets a modular monolith. Cohesive Task contracts, immutable
inputs/results, explicit composition, and independent tests are required before
any process or service split. Distribution is justified later by operational
needs; it is not inferred from Task membership.

An owner operation becomes a Task only when it needs at least one independent
reuse, durable identity/evidence, retry or authority scope, replay/cache/restart,
fan-out/fan-in, or separately testable contract. Parameterization and method
size alone are insufficient.

## Common evidence gates

- Immutable plan independence from live owners and providers.
- Exact separation of Mothership Task definition, Workflow execution-role projection, invocation, occurrence, attempt, result, handler, and Workflow run.
- Parent/child identity correlation without topology or history flattening.
- Provider-specialized Task parity without generic provider-field growth.
- Exact CPN enablement, selection, reservation, output admission, and firing.
- Crash, ambiguity, reconciliation, cancellation, and restart evidence before
  any effectful Task migration.
- Same-store replay and independent rebuild without owner effect re-execution.
- Owner payload and private-data exclusion from compact state.
- Cross-owner conformance before accepting SDK Task/Workflow APIs.
- Restricted-profile and parity evidence before relying on `projectkoios-snakes` in production.
- Migration equivalence before retiring any owner façade, the native conformance kernel, script, or historical engine.

## Issue register

Stable Workflow-local questions and external dependency gates remain in the
[provisional issue register](issues/). Cross-repository product decisions and
owner defects remain authoritative in their owning repositories.

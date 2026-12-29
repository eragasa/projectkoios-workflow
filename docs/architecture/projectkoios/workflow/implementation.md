# `projectkoios.workflow` implementation

> **Status: current prerelease architecture with future gates.** This file
> records boundaries implemented in the current Git tree and distinguishes
> separately gated future composition. It is not adoption, migration, release,
> deployment, or effect authorization.

## Responsibility

The current package separates the SDK distribution, reusable Petri-net packages,
Workflow compilation and execution libraries, optional service adapters, and
owner/host operational responsibilities. The SDK owns frozen records, nominal
ABCs where runtime interchangeability requires them, and validating template
methods.
`projectkoios.petrinet.cpn` owns canonical CPN values.
`projectkoios.petrinet.snakes` owns the optional restricted SNAKES adapter under
the existing production-adoption gates.

```mermaid
flowchart TD
    SDK[Workflow SDK contracts]
    CPN[projectkoios.petrinet.cpn]
    COMP[Workflow compilation library]
    RUN[Deterministic runtime library]
    SN[projectkoios.petrinet.snakes]
    HOST[Owner-controlled host adapters]
    STORE[Host persistence, scheduling, and authority]

    SDK --> COMP
    CPN --> COMP
    COMP --> RUN
    CPN --> SN
    SN --> RUN
    RUN -. immutable intents and outcomes .-> HOST
    HOST --> STORE
```

The source hierarchy is Mothership `Task` → SDK `Task` → SDK `Workflow`.
Ordinary nested Tasks merge into the containing flat CPN; nested Workflows remain
opaque and compile to separate plans.

Every Task method begins with `TaskMethodRouteKind`. A `PURE` method requires one
exact compatible `Firer` selection. An `EFFECTFUL` method requires one exact
compatible effectful-method implementation selection and never enters the
`Firer` path. A child `Workflow` is not a route enum value.

Effectful method support is a Workflow-library responsibility. The library owns
immutable descriptors, selections, semantic plan bindings, intents, outcomes,
correlation validation, and deterministic replay decisions. It does not execute
or persist the effect, schedule workers, mint authority, or implement
owner-domain behavior. Completed outcomes replay without reinvocation;
ambiguous outcomes prohibit automatic redispatch.

[`execution/effectful`](execution/effectful/) provides deterministic semantic
preimages, a pure append-only history fold, exact effectful-only plan admission,
route-specific scheduling, pure retained replay, and bounded one-transition
coordination. Its EEA-4 ports expose owner preparation and current application
authorization. The engine enforces both before public start and owns complete
generic event admission for supplied retained outcomes.

The shared `_scheduling.py` kernel is the sole CPN enablement,
selection, common outcome, and compiler-route classification authority for
Workflow execution and development coordination. No repository backend,
operation-owner adapter, reconciliation system, worker fleet, release, or
deployment composition is implemented.

Operation names, implementation revision names, runtime occurrence identifiers,
attempt ordinals, and new content hashes are validated by their owning records.
The effectful feature does not introduce a generic `Identity` base class or a
family of one-field identity wrappers. Serialization uses Mothership
`projectkoios.serialization`.

Each Workflow plan retains one exact canonical `CpnDefinition`. The restricted
SNAKES adapter reconstructs an ephemeral executable net from canonical values;
no live SNAKES object crosses the SDK, plan, or persistence boundary. A child
Workflow retains its own plan, marking, history, and replay correlation. Parent
and child commits remain separate.

The implemented `ExperimentalWorkflowPureAction*` chain remains bounded
compatibility evidence for the pure route. Its names, identity domains, schemas,
and canonical bytes do not change as a side effect of effectful compilation.

## Common evidence gates

- Exhaustive `TaskMethodRouteKind` compiler handling.
- Exact separation of pure and effectful implementation selections.
- Effectful plan identity changes for descriptor, manifest, path, boundary, or
  transition substitution.
- No effect execution during compilation or replay.
- Ambiguous outcomes block automatic redispatch.
- Child Workflow plans remain separate and acyclic.
- Owner payloads and private locators remain outside compact generic state.
- Cross-owner conformance before SDK adoption claims.
- Restricted-profile and parity evidence before relying on
  `projectkoios-snakes` in production.
- Repository-map registration, maintained release policy, exact pinning, and
  packaging review for the SNAKES dependency.
- Separate authorization before artifact designation, release, deployment, or
  owner adoption.

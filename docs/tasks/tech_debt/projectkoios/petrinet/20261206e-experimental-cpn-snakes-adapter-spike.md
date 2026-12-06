# Implement the experimental canonical CPN and SNAKES adapter spike

- **Task identity:** `20261206e-experimental-cpn-snakes-adapter-spike`
- **Status:** blocked on `20261206d-cpn-snakes-sibling-architecture` review
- **Owner:** `projectkoios-workflow` during Petri-net package incubation
- **Source scopes:** `projectkoios.petrinet.cpn` and `projectkoios.petrinet.snakes`
- **Architecture base:** pending reviewed architecture commit derived from `8603a11fa13fdb060a91abf5536aa3f49f52b583`
- **Dependency candidate:** `projectkoios-snakes@c959528c3b35c12563b7ba291ca036e1ebb58f7e`

## Objective

Tie Project Koios to the real maintained SNAKES runtime as early as possible through one bounded experimental slice, without claiming production support or weakening the closed canonical persistence boundary.

The spike must prove that canonical Project Koios CPN values can reconstruct a fresh `snakes.nets.PetriNet`, enumerate real SNAKES modes, fire an explicitly selected mode, project the successor into canonical values, and repeat a cycle after process-local live objects are discarded.

## Experimental spike flow

The architecture and implementation phases remain separate. The spike starts only after the sibling-package architecture receives independent review and a local phase commit.

```mermaid
flowchart TD
    A[Sibling-package architecture]
    R[Independent architecture review]
    C[Required architecture corrections]
    K[Local architecture phase commit]
    P[Exact optional SNAKES spike pin]
    M[Canonical CPN compatibility boundary]
    E[Restricted SnakesExecutionEngine]
    V[Real cyclic reconstruction and parity vectors]
    I[Independent implementation review]
    T[Next persistence and coordinator slice]

    A --> R
    R -->|blocking findings| C
    C --> R
    R -->|no blocking findings| K
    K --> P
    P --> M
    M --> E
    E --> V
    V --> I
    I -->|blocking findings| E
    I -->|no blocking findings| T
```

The package dependency direction keeps canonical values independent of the external runtime.

```mermaid
flowchart LR
    C[projectkoios.petrinet.cpn]
    A[projectkoios.petrinet.snakes]
    S[projectkoios-snakes<br/>snakes namespace]
    W[projectkoios.workflow]

    C --> A
    S --> A
    C --> W
    A --> W
```

One engine call reconstructs and releases all live SNAKES state.

```mermaid
sequenceDiagram
    participant W as Spike test or Workflow caller
    participant E as SnakesExecutionEngine
    participant C as Canonical CPN validators
    participant S as snakes.nets.PetriNet

    W->>E: enabled_bindings(definition, marking)
    E->>C: validate canonical inputs
    E->>S: reconstruct fresh trusted net
    E->>S: enumerate Transition.modes()
    S-->>E: substitutions
    E-->>W: canonical ordered bindings
    W->>E: fire(definition, marking, selected binding)
    E->>C: validate exact selected binding
    E->>S: reconstruct another fresh net
    E->>S: match mode and Transition.fire()
    S-->>E: ephemeral successor marking
    E->>C: validate canonical projection
    E-->>W: canonical firing result
```

The cyclic proof discards the live net after every firing and continues only from canonical retained values.

```mermaid
stateDiagram-v2
    [*] --> ArchitectureAttempt1
    ArchitectureAttempt1 --> ArchitectureReview1
    ArchitectureReview1 --> ArchitectureAttempt2: changes required
    ArchitectureAttempt2 --> ArchitectureReview2
    ArchitectureReview2 --> Implementation: no blocking findings
    Implementation --> [*]

    note right of ArchitectureReview1
      discard live SNAKES net
      reconstruct from canonical marking
    end note
```

## Entry gate

- [ ] The sibling-package architecture has independent `ReviewOutcome: NO_BLOCKING_FINDINGS`.
- [ ] Required architecture corrections are incorporated.
- [ ] The architecture is committed locally as one reviewable phase commit.
- [ ] The exact SNAKES revision remains an optional experimental dependency, not a production runtime requirement.

## Slice 1 — package and compatibility boundary

- [ ] Add `src/python/projectkoios/petrinet/cpn/` as the canonical package target.
- [ ] Preserve current `projectkoios.workflow.petrinet.colored` imports through an explicit compatibility boundary.
- [ ] Keep one implementation authority for each canonical class; do not create drifting duplicate CPN implementations.
- [ ] Preserve existing canonical JSON, identities, validation, exports, and behavior.
- [ ] Add package-boundary tests proving the new dependency direction and compatibility surface.

## Slice 2 — exact optional SNAKES dependency

- [ ] Add an explicitly named optional experimental extra for `projectkoios-snakes==0.9.33`.
- [ ] Pin the source to exact commit `c959528c3b35c12563b7ba291ca036e1ebb58f7e` in the lock source configuration.
- [ ] Keep the base installation importable without selecting the SNAKES extra.
- [ ] Record the dependency as LGPL experimental evidence; do not claim the production packaging gate is closed.

## Slice 3 — restricted `SnakesExecutionEngine`

- [ ] Add `src/python/projectkoios/petrinet/snakes/` and the final `SnakesExecutionEngine` service.
- [ ] Accept only validated canonical CPN definitions, markings, and selected bindings.
- [ ] Reconstruct a fresh `snakes.nets.PetriNet` for every enablement or firing call.
- [ ] Use only the explicitly accepted core surface: `PetriNet`, `Place`, `Transition`, `Marking`, `Value`, `Variable`, `Test`, `Inhibitor`, `MultiArc`, `Substitution`, reviewed type constraints, and generated-only `Expression`.
- [ ] Generate every SNAKES `Expression` internally from the closed Project Koios expression grammar; never forward caller Python source.
- [ ] Install exactly one fixed private adapter-owned output-wrapper constructor in evaluator globals for generated bound-variable outputs; admit no caller-controlled globals or names.
- [ ] Project enabled substitutions into canonical ordered bindings.
- [ ] Match and fire one explicitly selected binding, then project the canonical successor marking and token-occurrence evidence.
- [ ] Release all live SNAKES objects before returning.

## Required translation matrix

- [ ] Wrap every canonical token occurrence in one private immutable adapter token carrying place, deterministic occurrence key, color, value, and optional canonical token identity.
- [ ] Give equal anonymous tokens distinct operation-local occurrence keys while projecting them back to canonical multiplicity.
- [ ] Merge all canonical consume/read arcs for one place/transition pair into one deterministic SNAKES annotation because SNAKES accepts only one input annotation per pair.
- [ ] Represent consume demands with `Variable` and read demands with `Test(Variable(...))` inside the merged annotation.
- [ ] Post-filter SNAKES substitutions so distinct read demands reserve distinct occurrences while one occurrence may satisfy one consume and one read.
- [ ] Accept an inhibitor only when it is the sole input mode for its place/transition pair in Spike 1; reject mixed inhibit/read/consume shapes.
- [ ] Compile closed canonical guards only into generated `Expression` values and prove each supported operator/value-kind combination with parity vectors.
- [ ] Construct literal and bound-variable output wrappers only from validated canonical templates, using only the fixed private adapter-owned constructor for generated bound-variable expressions.
- [ ] Reject transitions declaring external-output variables until the later result-admission slice is reviewed.
- [ ] Fail closed for every canonical shape absent from the reviewed matrix; do not approximate unsupported semantics.

## Rejected boundaries

- [ ] Reject `PetriNet.declare()` and caller-controlled `PetriNet.globals`.
- [ ] Reject `snakes.plugins.load()` and dynamically extended net classes.
- [ ] Reject PNML ingestion and persistence.
- [ ] Reject pickle and live-object persistence.
- [ ] Reject arbitrary or caller-controlled imports, functions, classes, globals, callables, and Python source; permit only the fixed private adapter-owned output-wrapper constructor required by generated expressions.
- [ ] Provide no automatic fallback from SNAKES to the native firer.

## Acceptance vectors

- [ ] A real cyclic net routes architecture attempt one through a technical finding and back to architecture attempt two.
- [ ] The same net advances through a no-blocking review into an implementation phase.
- [ ] After every firing, discard the live SNAKES net, reconstruct from canonical definition and marking, and continue.
- [ ] Real SNAKES enablement and firing agree with the native conformance oracle for same-place merged arcs, two equal anonymous occurrences, identified tokens, distinct read reservations, consume/read sharing, inhibitor absence, generated guards, literal and variable outputs, and caller-order independence.
- [ ] Caller order does not change canonical enabled-binding order or successor identity.
- [ ] An unavailable or substituted selected binding fails closed without changing canonical state.
- [ ] No external effect, persistence write, Task mutation, Pi session, owner operation, or protected Git action occurs inside the engine.

## Validation

- Full Workflow and SDK test suites.
- Ruff and mypy on all production and test source.
- Locked all-extra environment synchronization.
- Base-install import test without the optional SNAKES extra.
- Experimental-extra clean-install import and cyclic-spike test.
- Wheel and sdist metadata inspection proving the optional dependency boundary.
- Mermaid and architecture topology validation.
- `git diff --check`.

## Review gate

The spike requires independent implementation review after validation. Technical review remains separate from production dependency adoption, LGPL packaging acceptance, owner migration, release, deployment, and any human authorization for protected operations.

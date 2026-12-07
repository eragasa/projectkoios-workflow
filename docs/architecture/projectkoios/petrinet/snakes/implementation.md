# `projectkoios.petrinet.snakes` implementation

## Responsibility

Implement the adapter against the exact optional `projectkoios-snakes` revision without copying SNAKES semantics into Project Koios. The base CPN package remains free of the third-party dependency.

SNAKES is intentionally flexible and therefore not itself a security boundary. `snakes.nets.Evaluator` executes Python with `eval` and `exec`; `Expression` accepts Python source strings; plugins dynamically extend or replace net classes; and `snakes.pnml` discovers/imports modules and includes pickle handling. The restricted adapter must constrain how those facilities are reached rather than claiming they are safe for untrusted input.

```mermaid
flowchart TD
    D[Canonical CPN definition]
    M[Canonical CPN marking]
    V[Validate closed Project Koios profile]
    T[Translate reviewed values and expressions]
    N[Construct ephemeral snakes.nets.PetriNet]
    E[Enumerate Transition.modes]
    S[Match explicitly selected canonical binding]
    F[Transition.fire]
    P[Convert successor and occurrence audit to canonical CPN records]
    X[Dispose live SNAKES net]

    D --> V
    M --> V
    V --> T
    T --> N
    N --> E
    E --> S
    S --> F
    F --> P
    P --> X
```

The allowed core surface is explicit: `PetriNet`, `Place`, `Transition`, `Marking`, `Value`, `Variable`, `Test`, `Inhibitor`, `MultiArc`, `Substitution`, reviewed place type constraints, and generated-only `Expression`. Caller-provided Python source is never forwarded directly. Every SNAKES `Expression` is generated internally from the closed Project Koios expression grammar and compared against parity vectors.

### Fail-closed CPN translation profile

The first spike supports only the following explicit translation matrix. Any shape not listed as supported fails before constructing a live net.

| Canonical feature | SNAKES representation | First-spike rule |
| --- | --- | --- |
| Token occurrence | Private immutable adapter-owned occurrence wrapper | The wrapper carries place, deterministic occurrence key, explicit predecessor/produced origin, color, canonical value, and optional identified-token identity. The origin makes input and output coordinates structurally disjoint even when owner-controlled lexical identities produce equal keys. It is never persisted or returned. |
| Anonymous duplicates | Distinct occurrence wrappers derived from canonical place order | SNAKES sees distinct hashable occurrences; conversion restores canonical multiplicity without retaining wrapper identity. |
| Identified token | Occurrence wrapper retaining the canonical token identity | Identity must convert back exactly. |
| Place color admission | `Place` constrained to the fixed occurrence-wrapper type plus canonical pre/post-validation | SNAKES type checking does not replace canonical color validation. |
| `CONSUME` patterns | `Variable` members, merged with `MultiArc` for one place/transition pair | One occurrence cannot satisfy two consume demands. |
| `READ` patterns | `Test(Variable(...))`, merged into the same input annotation | Canonical post-filtering requires distinct occurrences for distinct read demands while allowing one occurrence to satisfy one consume plus one read. |
| `INHIBIT` pattern | `Inhibitor(Value(adapter-owned witness))` over the freshly reconstructed marking | Spike 1 accepts an inhibitor only when it is the sole input mode for that place/transition pair. The witness is a matching occurrence when blocked and a fixed absent sentinel when clear. SNAKES 0.9.33 enumerates the correct mode but cannot re-check an inhibitor alongside unrelated bound inputs during `fire`; after retaining an exact zero-count inhibitor audit, the adapter removes only those inhibitor-only input pairs before calling `Transition.fire`. Mixed inhibit/read/consume shapes fail closed. |
| Multiple canonical arcs for one place/transition | One deterministically merged SNAKES input annotation | Merge order follows canonical arc and pattern order; incompatible combinations fail closed because SNAKES permits only one input annotation per pair. |
| Closed guard | Generated-only `Expression` over occurrence-wrapper primitive fields | Every canonical operator and value kind must have a stated parity vector before support; unknown operators or kinds fail closed. |
| Literal output template | `Value` containing a prevalidated output occurrence wrapper | Output identity and color are computed canonically. |
| Bound-variable output template | Generated-only `Expression` calling exactly one fixed private adapter-owned wrapper constructor installed in evaluator globals | No caller-controlled globals, names, imports, attribute discovery, or source are admitted. |
| External-output variable | No translation in Spike 1 | Transitions declaring external-output variables fail closed until the later result-admission slice is reviewed. |

```mermaid
flowchart TD
    C[Canonical place/transition arcs]
    G[Group by place and transition]
    M[Merge consume and read demands]
    I{Inhibitor mixed with another mode?}
    W[Wrap each canonical token occurrence]
    S[Construct one SNAKES annotation per pair]
    E[Enumerate SNAKES substitutions]
    P[Canonical occurrence-allocation post-filter]
    B[Canonical enabled bindings]
    F[Closed unsupported-profile failure]

    C --> G
    G --> I
    I -->|yes| F
    I -->|no| M
    M --> W
    W --> S
    S --> E
    E --> P
    P --> B
```

Parity vectors cover same-place arc merging, two equal anonymous occurrences, identified tokens, distinct read reservations, permitted consume/read sharing, inhibitor absence and firing, caller-order independence, binding conversion, and complete consumed/read/inhibitor/produced audit coordinates. The adapter never assumes that raw SNAKES substitutions or an equal successor multiset alone prove canonical occurrence semantics.

The adapter prohibits:

- `PetriNet.declare()` and caller-controlled entries in `PetriNet.globals`;
- `snakes.plugins.load()` or any dynamically extended net class;
- PNML as an ingestion or persistence boundary;
- pickle and live-object persistence;
- arbitrary or caller-controlled imports, functions, classes, globals, or callables in tokens or expressions; the sole exception is the fixed private adapter-owned wrapper constructor required by generated output expressions;
- SNAKES-owned scheduling, persistence, effects, retries, or child runs; and
- automatic fallback to the native CPN firer.

```mermaid
sequenceDiagram
    participant W as Workflow coordinator
    participant A as projectkoios.petrinet.snakes
    participant C as projectkoios.petrinet.cpn
    participant S as snakes.nets.PetriNet

    W->>A: enabled_bindings(definition, marking)
    A->>C: validate canonical inputs
    A->>S: construct ephemeral trusted net
    A->>S: Transition.modes()
    S-->>A: SNAKES substitutions
    A-->>W: canonical ordered bindings
    W->>A: fire(definition, marking, selected binding)
    A->>C: validate selected binding against current enablement
    A->>S: reconstruct and Transition.fire(mode)
    S-->>A: mutated ephemeral marking
    A->>C: validate converted successor
    A-->>W: canonical firing result
```

The exact runtime loader verifies the direct-VCS repository, requested revision, resolved commit, and that the ambient `snakes`, `snakes.nets`, and `snakes.typing` module origins are inside the installed `projectkoios-snakes` distribution. A same-version path-shadow package fails closed.

The experimental slice must prove a real cyclic net and canonical reconstruction after every firing. Production reliance remains gated on fork hardening, exact final pinning, repository registration, branch/release policy, LGPL packaging review, and independent parity review.

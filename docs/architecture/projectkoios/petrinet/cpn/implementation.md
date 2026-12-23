# `projectkoios.petrinet.cpn` implementation

## Responsibility

Implement canonical CPN values as frozen, bounded, nominal records with deterministic validation, owner-scoped lexical names, runtime identifiers, canonical content identities, and exact semantics versions. The package has no dependency on SNAKES, Workflow persistence, scientific owners, or effect adapters.

The former `projectkoios.workflow.petrinet.colored` source was the migration baseline, not the target API. The unreleased API now uses semantic package paths and actual `Cpn*` declarations. No compatibility aliases or package-initializer export registries are retained.

## Package ownership

Every `__init__.py` is documentation-only. Callers import directly from the leaf that owns a declaration.

| Semantic path | Owned declarations |
| --- | --- |
| `name/owner_scoped.py` | shared owner-scoped lexical-name field, validation, domain, and semantic-key behavior |
| `identifier/owner_scoped.py` | shared owner-scoped runtime-identifier field, validation, domain, and semantic-key behavior |
| `content/identity.py` | shared lowercase SHA-256 field, validation, content domain, and semantic-key behavior |
| `content/state.py`, `content/digest.py` | general typed CPN state construction and SHA-256 over the standard Project Koios typed-record JSON boundary |
| `binding/state.py`, `token/state.py`, `value/state.py` | focused typed identity-state construction for canonical bindings, tokens, and values; `BindingState` preserves definition-declared assignment order and backs the retained `binding_state()` mapping compatibility surface |
| `semantics/version.py` | shared exact-version field, validation, semantics domain, and semantic-key behavior |
| `semantics/installed.py` | single CPN-owner source for installed definition validation, marking validation, expression evaluation, enablement, ordering, selection, and firing identities consumed by services and Workflow profile compatibility |
| `definition/name.py`, `arc/name.py`, `color/name.py`, `place/name.py`, `transition/name.py` | owner-scoped lexical names |
| `marking/identifier.py`, `token/identifier.py` | owner-scoped runtime identifiers |
| `binding/variable/name.py` | transition-local `CpnBindingVariableName` |
| `values.py`, `markings.py`, `expressions.py`, `definitions.py`, `validation.py` | immutable canonical records and structural validators retained by cohesive subject |
| `expression/evaluator/service.py`, `expression/evaluator/version.py` | closed expression evaluation and its exact semantics version |
| `ordering/policy/version.py` | deterministic ordering semantics version |
| `enablement/failure.py`, `enablement/result/identity.py`, `enablement/result/record.py` | closed enablement result state |
| `transition/enabler/service.py`, `transition/enabler/version.py` | complete deterministic enablement and its version |
| `selection/directive/{identity,record}.py`, `selection/result/{identity,record}.py` | directed-selection and selection-result state |
| `binding/selector/service.py`, `binding/selector/version.py` | binding selection and its version |
| `firing/input.py`, `firing/audit.py`, `firing/failure.py`, `firing/result/{identity,record}.py` | complete firing input, audit, failure, and result state |
| `transition/firer/service.py`, `transition/firer/version.py` | pure transition firing and its version |

Imported CPN declarations use private aliases inside consuming modules. A declaration is therefore visible by its `Cpn*` name only from its owning leaf module.

```mermaid
flowchart TD
    B[Shared semantic bases]
    I[Subject identifiers and names]
    R[Canonical records]
    V[Structural validation]
    E[Expression evaluator]
    N[Transition enabler]
    S[Binding selector]
    F[Transition firer]
    C[Project Koios typed-record serialization]
    H[Content identities]
    P[Documentation-only package initializers]

    B --> I
    I --> R
    R --> V
    R --> E
    V --> N
    E --> N
    N --> S
    S --> F
    R --> F
    N --> C
    S --> C
    F --> C
    C --> H
    P -. no re-exports .-> B
```

## Canonical serialization and identities

CPN domain code constructs mappings of `SerializableValue`. The Project Koios `BaseTypedRecord` boundary owns `to_dict()`, `to_json()`, `from_dict()`, and `from_json()`, and `TypedJsonMappingSerializer` owns canonical JSON encoding. CPN code contains no direct `json.dumps` identity strategy.

The spike had no retained consumers when this boundary was corrected. Content identities were therefore regenerated under `projectkoios.petrinet.cpn` domains rather than retaining historical `ksdft2effmass` labels or compatibility hashes.

```mermaid
sequenceDiagram
    participant O as CPN semantic operation
    participant M as Domain state mapping
    participant R as BaseTypedRecord
    participant J as Project Koios typed JSON
    participant H as Content identity

    O->>M: construct Mapping[str, SerializableValue]
    M->>R: from_dict(mapping)
    R->>J: to_json()
    J-->>R: canonical typed JSON bytes
    R->>H: SHA-256(bytes)
    H-->>O: Cpn*ContentIdentity
```

Definitions and markings remain immutable. Correction creates a new identifier or content identity rather than mutating retained state. Place capacity is not part of the current canonical model and requires a separate schema task before introduction.

The native transition enabler and firer remain a bounded conformance oracle while the restricted SNAKES adapter is evaluated. Production code must not choose both engines or silently fall back between them. Canonical enabler, selector, and firer services consume the identities in `semantics/installed.py`; Workflow does not repeat those strings when it constructs its complete installed execution-profile descriptor.

The [`binding`](binding/) architecture documents the CPN-owned serialized
binding boundary now consumed directly by Workflow effectful identity
derivation. This consumption does not transfer scheduling or binding ownership
to Workflow.

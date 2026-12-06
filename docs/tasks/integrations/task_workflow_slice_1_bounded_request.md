# Task/Workflow Slice 1 bounded implementation request

## Status and authorization boundary

This is the no-code bounded-scope request that follows the
[Slice 0 frozen-alpha witness](task_workflow_slice_0_frozen_alpha_witness.md).
It proposes one exact implementation slice for the separately versioned,
unreleased `projectkoios-workflow-sdk==0.2.0a1` source candidate.

The request is not implementation authorization. It changes no package metadata
or source. Simulations and Ingestion must review the exact request before the
operator is asked to authorize code. Owner review does not authorize code,
public API promotion, owner adoption, migration, effects, child runtime,
commit, push, upload, release, or deployment.

## Exact requested operation

After separate operator authorization, implement only:

1. two SDK-owned content identity classes;
2. the role-free Task payload contract;
3. the exact six-field domain payload reference;
4. private canonical/validation helpers for those two records; and
5. frozen-alpha compatibility plus adversarial tests.

Do not implement Task/Workflow definitions, source ABCs, ports, routes, compiler
behavior, plans, child DTOs, runtime orchestration, persistence, conversions,
owner adapters, or effects.

## Exact target and version separation

| Concern | Exact decision for Slice 1 |
| --- | --- |
| Distribution candidate | `projectkoios-workflow-sdk==0.2.0a1` |
| Import root | existing `projectkoios.workflow_sdk` |
| Candidate status | unreleased, unpromoted, and not an owner dependency |
| Frozen alpha artifact | exact `0.1.0a1` witness; never rebuilt or republished |
| Existing root exports | unchanged |
| Existing `WORKFLOW_SDK_VERSION` | remains exactly `0.1.0a1` because it is embedded in the frozen alpha contract |
| New record contract version | exact built-in string `0.2.0a1`, retained once where defined |
| Installed distribution version | observed only through package metadata as `0.2.0a1` during candidate tests |

The distribution version and embedded record-contract versions are deliberately
separate. Changing the existing root constant to `0.2.0a1` would change alpha
constructor defaults, accepted values, and canonical bytes. Slice 1 therefore
leaves `projectkoios.workflow_sdk.__init__` byte-identical. A new root-level
version export, public re-export policy, and documentation rename remain part of
the distinct public-API promotion gate.

## Exact file scope

### Existing files allowed to change

| File | Exact permitted change |
| --- | --- |
| `sdk/pyproject.toml` | Change distribution version only from `0.1.0a1` to `0.2.0a1`; package name, build backend, Python floor, dependencies, and package discovery remain unchanged. |
| `sdk/README.md` | Describe the unreleased `0.2.0a1` candidate, the frozen carried `0.1.0a1` surface, and the non-promoted payload candidate; add no release/adoption claim. |
| `sdk/src/python/projectkoios/workflow_sdk/identities.py` | Add only `WorkflowTaskPayloadContractIdentity` and `WorkflowDomainPayloadReferenceIdentity`; do not alter any existing class, helper, order, meaning, or `__all__`. |
| `sdk/src/python/projectkoios/workflow_sdk/payloads.py` | Add only `WorkflowTaskPayloadContract` and `WorkflowDomainPayloadReference`; do not alter existing alpha records or existing `__all__`. |

### New files allowed

```text
sdk/src/python/projectkoios/workflow_sdk/_task_contract_validation.py
sdk/src/python/projectkoios/workflow_sdk/_task_contract_serialization.py
sdk/tests/fixtures/workflow_sdk_0_1_0a1_vectors.json
sdk/tests/test_sdk_alpha_compatibility.py
sdk/tests/test_task_contract_slice_1.py
```

The two underscore modules are private implementation. The fixture contains the
seven Slice 0 vector lengths/digests and their exact constructor inputs; it is
test evidence, not a public wire schema.

### Files explicitly forbidden in Slice 1

```text
sdk/src/python/projectkoios/workflow_sdk/__init__.py
sdk/src/python/projectkoios/workflow_sdk/_validation.py
sdk/src/python/projectkoios/workflow_sdk/firing.py
sdk/src/python/projectkoios/workflow_sdk/integration.py
sdk/src/python/projectkoios/workflow_sdk/serialization.py
sdk/src/python/projectkoios/workflow_sdk/py.typed
sdk/tests/test_sdk_alpha.py
src/python/**
tests/**
```

No owner repository file may change. If implementation requires any other file,
stop and return a revised documentation request rather than widening the slice.

## Exact candidate types

### `WorkflowTaskPayloadContractIdentity`

A frozen, slotted nominal record with exactly `value: str`. The value must be:

```text
projectkoios.workflow.task-payload-contract:1:<64 lowercase hexadecimal digits>
```

The digest suffix identifies the exact canonical Task payload-contract semantic
bytes below. An arbitrary lexical identity or a frozen alpha content identity is
not interchangeable with this class.

### `WorkflowDomainPayloadReferenceIdentity`

A frozen, slotted nominal record with exactly `value: str`. The value must be:

```text
projectkoios.workflow.payload-reference:1:<64 lowercase hexadecimal digits>
```

It identifies the complete six-field reference, not the owner payload bytes.
It is distinct from the reference's `sha256` field.

### `WorkflowTaskPayloadContract`

A frozen, slotted, keyword-only record with exact fields:

```text
identity: WorkflowTaskPayloadContractIdentity  # derived; init=False
owner_identity: WorkflowPayloadOwnerIdentity
payload_type_identity: WorkflowPayloadTypeIdentity
schema_identity: WorkflowPayloadSchemaIdentity
codec_identity: WorkflowPayloadCodecIdentity
representation_identity: WorkflowPayloadRepresentationIdentity
media_type: str
maximum_owner_byte_length: int
contract_version: str
```

Construction requires exact nominal types, a lowercase parameter-free media
type, an exact positive built-in signed-64 integer, and
`contract_version == "0.2.0a1"`. Boolean is not an integer. The constructor
derives `identity` once from the canonical semantic state and admits no
caller-supplied identity.

`maximum_owner_byte_length` is a transport-neutral owner-payload bound. It is
not silently limited to the frozen alpha 4 MiB inline payload bound. A later
compatibility adapter must separately prove that a value selected for alpha
inline firing satisfies every unchanged alpha per-payload and aggregate bound.

### `WorkflowDomainPayloadReference`

A frozen, slotted, keyword-only record with exactly these six retained fields:

```text
payload_identity: str
schema_identity: WorkflowPayloadSchemaIdentity
media_type: str
sha256: str
byte_size: int
artifact_identity: str
```

It has no retained identity, version, owner, codec, representation, envelope,
locator, path, credential, payload bytes, or decoded value. A read-only computed
`identity` property may return `WorkflowDomainPayloadReferenceIdentity`; that
property is not a dataclass field and is not serialized into the six-field
reference.

`payload_identity` and `artifact_identity` are exact built-in, nonempty,
stripped ASCII strings of at most 512 bytes without controls. They reject
machine-path spellings. `schema_identity` reuses the frozen alpha nominal class
without reinterpretation. `media_type` is a lowercase parameter-free JSON media
type whose subtype is `json` or ends in `+json`, bounded to 512 ASCII bytes.
`sha256` is exactly 64 lowercase hexadecimal digits over owner payload bytes.
`byte_size` is an exact positive built-in signed-64 integer. Generic Workflow
cannot verify digest/size against owner bytes unless those bytes are separately
supplied at an authorized adapter boundary.

## Canonical serialization and identity profiles

### Common construction rules

- canonical state uses exact built-in mappings, strings, and integers;
- Boolean is rejected wherever an integer is required;
- duplicate, missing, and unknown keys are rejected by any private decoder;
- UTF-8 is strict and has no byte-order mark or leading/trailing bytes;
- keys are sorted lexically and separators are compact `,` and `:`;
- no floating-point value, `NaN`, infinity, path, live object, or arbitrary
  mapping is admitted; and
- decoding reconstructs exact nominal records, recomputes the identity, then
  re-encodes and requires byte equality.

No generic codec registry, class-object dispatch, public codec base, artifact
resolver, or owner callback is introduced.

### Task payload-contract identity profile

The identity semantic state contains exactly:

```text
owner_identity
payload_type_identity
schema_identity
codec_identity
representation_identity
media_type
maximum_owner_byte_length
contract_version
```

Nominal identities contribute only their exact `.value`. The derived
`identity` field is excluded. `contract_version` appears exactly once and must
be `0.2.0a1`. Canonical semantic bytes are equivalent to:

```python
json.dumps(
    semantic_state,
    ensure_ascii=True,
    allow_nan=False,
    separators=(",", ":"),
    sort_keys=True,
).encode("utf-8")
```

The result must not exceed 4,096 bytes. The record identity is exactly:

```text
projectkoios.workflow.task-payload-contract:1:<sha256(canonical-semantic-bytes)>
```

The literal prefix supplies the domain/version separator. It is not included a
second time in semantic state.

### Six-field reference profile

Canonical reference state contains exactly:

```text
payload_identity
schema_identity
media_type
sha256
byte_size
artifact_identity
```

`schema_identity` contributes its exact `.value`. There is no identity or
contract-version field. Canonical reference bytes use the already accepted
CPN-binding profile:

```python
json.dumps(
    reference_state,
    ensure_ascii=False,
    allow_nan=False,
    separators=(",", ":"),
    sort_keys=True,
).encode("utf-8")
```

The bytes must not exceed 4,096 bytes. The computed identity is exactly:

```text
projectkoios.workflow.payload-reference:1:<sha256(canonical-six-field-bytes)>
```

No seventh/version/envelope field is permitted.

## Dependency and nominal-conversion closure

Slice 1 imports only the Python standard library and the frozen alpha nominal
payload identity classes from the same SDK. It imports no Workflow service,
compiler, CPN runtime, persistence, owner package, optional dependency, or
full-runtime identity.

The exact conversion decisions are:

| Source | Decision |
| --- | --- |
| `WorkflowPayloadOwnerIdentity`, `WorkflowPayloadTypeIdentity`, `WorkflowPayloadSchemaIdentity`, `WorkflowPayloadCodecIdentity`, `WorkflowPayloadRepresentationIdentity` | Reuse the exact frozen classes in the role-free Task contract; no conversion or relabeling. |
| `WorkflowPayloadContract` | No automatic conversion. Its embedded role and inline maximum have different semantics. A later adapter must move the role to a port and prove every field and bound. |
| `WorkflowInlinePayload` | No conversion to a retained reference. A later authorized artifact operation must retain exact bytes and return an immutable artifact identity before a six-field reference can be assembled. |
| Any full-runtime or experimental payload/reference identity | Unsupported in Slice 1; no string-copy conversion. |
| Six-field owner/KSD-shaped references | Structural compatibility evidence only. A future typed owner adapter must prove exact field meaning and canonical bytes; Slice 1 imports no owner type. |

No conversion function is implemented in this slice.

## Required tests

### Frozen-alpha non-regression

- verify the Slice 0 source hashes against the frozen revision, never against
  changed `0.2.0a1` source;
- preserve the exact root export names and values;
- preserve all existing module `__all__` inventories;
- preserve every existing class signature, dataclass field order,
  inheritance/abstractness property, method signature, validation bound, and
  rejection outcome;
- reconstruct all seven frozen canonical vectors, require exact byte length and
  SHA-256, decode, typed-reconstruct, re-encode, and require byte equality;
- run the unchanged frozen `sdk/tests/test_sdk_alpha.py` with 14 passing tests;
- confirm the candidate has no unconditional runtime dependency; and
- assert no `0.1.0a1` wheel is built from changed source.

### New candidate invariants

- exact type, Boolean-as-integer, ASCII/control/path, digest, media-type, and
  signed-64 bounds;
- frozen/slotted/keyword-only construction and mutation rejection;
- exact six retained reference fields and absence of a seventh/version/envelope
  field;
- exact role-free Task contract fields and absence of inline payload/role;
- equal-string cross-class identity rejection;
- derived-identity self-exclusion and mismatch rejection;
- one-bit/one-field mutation changes the applicable identity;
- canonical key ordering, strict re-encode equality, duplicate/unknown/missing
  rejection, malformed UTF-8, BOM, trailing bytes, and 4,096-byte bound;
- exact domain prefixes and lowercase digest suffixes;
- reference payload digest remains distinct from reference-record identity;
- import-closure AST check proving standard-library plus same-SDK dependency
  only; and
- public-root and frozen module-`__all__` inventories remain unchanged.

### Candidate packaging

- build the `0.2.0a1` candidate twice with fixed inputs and require byte-identical
  wheels;
- inspect every wheel member and `RECORD` row;
- install into a fresh Python 3.14 environment without dependencies;
- run `pip check` and imports under `python -I`; and
- label every resulting wheel as local, unreleased, and noncanonical.

No Simulations, Ingestion, KSD, calculator, artifact store, network provider,
service runtime, or effect is invoked.

## Compatibility effect

If later authorized and implemented, Slice 1 changes only the unreleased
candidate source and local candidate artifact:

- distribution metadata becomes `0.2.0a1`;
- the two new candidate identities and two new candidate payload records exist
  in their owning submodules but are not root-exported or owner-adopted;
- frozen alpha classes, root constants, module exports, canonical bytes, and
  validation behavior remain exact;
- no retained Workflow record or owner record changes; and
- no runtime path consumes the new types.

The public-API promotion gate must later decide module `__all__`, root version
nomenclature, supported imports, final codec exports, and compatibility policy.
Source visibility in an unreleased candidate is not owner adoption or release.

## Reversibility

Before release/adoption the slice is fully reversible by restoring the four
allowed existing files and removing the five new files. There is no database,
retained-record, owner-dependency, network, or external-effect rollback. The
frozen `0.1.0a1` artifact remains independently identified and unchanged.

If any test requires changing an alpha class, alpha canonical byte, frozen root
constant, existing `__all__`, service file, owner file, or retained schema, stop
and report `CHANGES_REQUIRED`; do not repair by widening the slice.

## Review and requested authorization

Before an operator authorization request is made:

- [x] Simulations reviewed this exact request against clean pin
  `c69c3fe5a949e631c6201f2f7d92297c90a5eb11`, the accepted common contract,
  and the frozen-alpha witness: `ReviewOutcome: NO_BLOCKING_FINDINGS`;
  `OperatorRequest: NONE`.
- [x] Ingestion reviewed this exact request against clean pin
  `df29924c72722fbd2eaef524ba8415cdb31c894f`, its no-child/no-adapter
  boundary, and the six-field reference contract:
  `ReviewOutcome: NO_BLOCKING_FINDINGS`; `OperatorRequest: NONE`.
- [x] Workflow reconciled the reviews; no deterministic correction or technical
  blocker remains.

Both owners accepted the exact witness/request as documentation and planning
evidence only. The immediate operator request is now separate authorization to
implement only the exact files, types, profiles, and tests above. That
authorization would permit local source/test changes and local candidate builds
only. It would not authorize public API promotion, owner adoption, effects,
child runtime, migration, commit, push, upload, tag, release, or deployment.

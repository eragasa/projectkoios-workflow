# Task/Workflow Slice 0 frozen SDK alpha witness

## Status and boundary

This documentation completes the no-code frozen-alpha witness required by
[the Task/Workflow implementation and compatibility plan](task_workflow_contract_implementation_plan.md).
It identifies the exact standalone SDK `0.1.0a1` baseline against which the
unreleased `projectkoios-workflow-sdk==0.2.0a1` source candidate must be tested.

This is a compatibility witness, not a release or canonical-artifact
designation. It does not change package metadata, source, tests, an owner
repository, or a retained artifact. It authorizes no SDK implementation, public
API promotion, owner adoption, migration, effect, child runtime, commit, push,
upload, tag, release, or deployment.

## Exact baseline identities

| Item | Exact value |
| --- | --- |
| Distribution | `projectkoios-workflow-sdk` |
| Frozen contract/artifact version | `0.1.0a1` |
| Import root | `projectkoios.workflow.sdk` |
| Public package-source pin | `fe600fa1b857cd030832b226a8e21e0a30f4f1b6` |
| License-corrected build-source pin | `a103687d472ff37d367c150ef565b01d4df23e4a` |
| Corrected reproducible wheel | `projectkoios_workflow_sdk-0.1.0a1-py3-none-any.whl` |
| Corrected wheel SHA-256 | `49d6bf1aa4c1fa32ae2385f800d2146af90f70e9d58412e5ce71a2b9e0b7de50` |
| Corrected wheel size | 22,006 bytes |
| Corrected wheel entries | 13 unique entries |
| Python | `3.14.6` |
| Build frontend | `build==1.6.1` |
| Build backend | `setuptools==84.0.0` |
| Other fixed builders | `packaging==26.3`, `pyproject-hooks==1.3.3` |
| Reproducible environment | `SOURCE_DATE_EPOCH=1792207647`, `PYTHONHASHSEED=0`, `LC_ALL=C`, `TZ=UTC` |

The eight package-source files are byte-identical between the two pins. The
later pin adds the packaged Apache-2.0 license and its exact build/test policy;
it does not alter the package source. The earlier local wheel with SHA-256
`925f6974c49c8935ebf2f002b18c86d29375e1b11c3ffc17a29d305fb8095ff4`
is retained historical evidence without the packaged license. It is not the
Slice 0 baseline and is not rewritten.

## Frozen source hashes

These hashes are over exact blobs at build-source pin
`a103687d472ff37d367c150ef565b01d4df23e4a`:

| Source | Bytes | SHA-256 |
| --- | ---: | --- |
| `sdk/pyproject.toml` | 1,110 | `b4cce5f5629d8c4e5c39cfbd88bc4f0f5248040de63fb220cd9d1dbf05ecd62f` |
| `sdk/README.md` | 1,072 | `abfadf462f17a8a69bcd91165573ba3614533e0d283595fed4c353429ff8adac` |
| `sdk/LICENSE` | 11,357 | `c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4` |
| `sdk/tests/test_sdk_alpha.py` | 18,518 | `73a1263eea09b8a79c73d373477b23ed9f2fb0d2e6dd5a320fb53fd2ae1d1579` |
| `sdk/src/python/projectkoios/workflow_sdk/__init__.py` | 218 | `46132bae347e178a4dc4e4d0efe9717551da2d7f1679be43eddd646bc9582d0a` |
| `sdk/src/python/projectkoios/workflow_sdk/_validation.py` | 6,895 | `38e394e7169bb9ec0ac77989b10100c1f3c86ed05655bced30e88bebf0af2e3b` |
| `sdk/src/python/projectkoios/workflow_sdk/firing.py` | 24,891 | `791102e7f8b122826281ae5990ba016bb1fceee956f26ddedc0ed226f1f75e2a` |
| `sdk/src/python/projectkoios/workflow_sdk/identities.py` | 3,904 | `32500383d7b255d5051921d6fda3a01bf7e5329e7693e6d2ef63adf9200f6eb1` |
| `sdk/src/python/projectkoios/workflow_sdk/integration.py` | 3,919 | `40b7ec2aa81873656b2590df399204987a60f590d1741e824170c91d5c17e257` |
| `sdk/src/python/projectkoios/workflow_sdk/payloads.py` | 4,359 | `54858c4c05a207808855a170812c134f958d535641ffbdcd5a07782ead411abd` |
| `sdk/src/python/projectkoios/workflow_sdk/py.typed` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `sdk/src/python/projectkoios/workflow_sdk/serialization.py` | 30,312 | `ac2f2b1c156c040f0aff49778363bac825e8f959e67e00bd716eb39a1189dac1` |

A future source file may differ only as part of the separately versioned
`0.2.0a1` candidate. No changed file may be rebuilt or represented as
`0.1.0a1`.

## Exact corrected wheel inventory

The wheel reconstructed from the clean archived build-source pin with the fixed
offline-available builder versions reproduced the prior two-public-clone SHA-256
exactly.

| Wheel member | Bytes | SHA-256 |
| --- | ---: | --- |
| `projectkoios/workflow_sdk/__init__.py` | 218 | `46132bae347e178a4dc4e4d0efe9717551da2d7f1679be43eddd646bc9582d0a` |
| `projectkoios/workflow_sdk/_validation.py` | 6,895 | `38e394e7169bb9ec0ac77989b10100c1f3c86ed05655bced30e88bebf0af2e3b` |
| `projectkoios/workflow_sdk/firing.py` | 24,891 | `791102e7f8b122826281ae5990ba016bb1fceee956f26ddedc0ed226f1f75e2a` |
| `projectkoios/workflow_sdk/identities.py` | 3,904 | `32500383d7b255d5051921d6fda3a01bf7e5329e7693e6d2ef63adf9200f6eb1` |
| `projectkoios/workflow_sdk/integration.py` | 3,919 | `40b7ec2aa81873656b2590df399204987a60f590d1741e824170c91d5c17e257` |
| `projectkoios/workflow_sdk/payloads.py` | 4,359 | `54858c4c05a207808855a170812c134f958d535641ffbdcd5a07782ead411abd` |
| `projectkoios/workflow_sdk/py.typed` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `projectkoios/workflow_sdk/serialization.py` | 30,312 | `ac2f2b1c156c040f0aff49778363bac825e8f959e67e00bd716eb39a1189dac1` |
| `projectkoios_workflow_sdk-0.1.0a1.dist-info/licenses/LICENSE` | 11,357 | `c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4` |
| `projectkoios_workflow_sdk-0.1.0a1.dist-info/METADATA` | 1,603 | `ebe5ae5d22e01621eb7dfbfdaec4bbbffe9d7f624919807bcb5174e98a848006` |
| `projectkoios_workflow_sdk-0.1.0a1.dist-info/WHEEL` | 91 | `61532836a2b3111b7ec23519c09df7c41180c27165fb872a6d8913b566b88ad1` |
| `projectkoios_workflow_sdk-0.1.0a1.dist-info/top_level.txt` | 13 | `421c02473d749da24eaef315441cdba654c78be089cdd74d45e69c46501e924c` |
| `projectkoios_workflow_sdk-0.1.0a1.dist-info/RECORD` | 1,254 | `a7fce7e4840296a79f40260dea6dc60e926e15e2ee943f1633d14e347890ed1d` |

Every non-`RECORD` member's URL-safe Base64 SHA-256 and byte length match its
`RECORD` row. The `RECORD` self-row has empty digest and length. Metadata is
exactly name `projectkoios-workflow-sdk`, version `0.1.0a1`, Python `>=3.14`,
`License-Expression: Apache-2.0`, and no unconditional runtime dependency.
Development requirements remain extra-only.

## Frozen import and public-symbol inventory

The installed wheel imports these modules under `python -I`:

```text
projectkoios.workflow.sdk
projectkoios.workflow.sdk._validation
projectkoios.workflow.sdk.firing
projectkoios.workflow.sdk.identities
projectkoios.workflow.sdk.integration
projectkoios.workflow.sdk.payloads
projectkoios.workflow.sdk.serialization
```

`py.typed` is a package-data marker, not an importable module. The package root
exports exactly `WORKFLOW_SDK_CONTRACT_ID == "projectkoios.workflow.sdk"` and
`WORKFLOW_SDK_VERSION == "0.1.0a1"`.

### Public classes and record fields

All 18 identity classes have constructor `(value: str)`, one frozen/slotted
field `value`, and nominal equality:

```text
WorkflowAttemptIdentity
WorkflowDefinitionIdentity
WorkflowFirerIdentity
WorkflowFirerImplementationIdentity
WorkflowFiringRequestIdentity
WorkflowFiringResultIdentity
WorkflowIntegrationIdentity
WorkflowIntegrationManifestIdentity
WorkflowMarkingIdentity
WorkflowNetInstanceIdentity
WorkflowOccurrenceIdentity
WorkflowPayloadCodecIdentity
WorkflowPayloadOwnerIdentity
WorkflowPayloadRepresentationIdentity
WorkflowPayloadSchemaIdentity
WorkflowPayloadTypeIdentity
WorkflowTransitionBindingIdentity
WorkflowTransitionIdentity
```

The exact remaining record fields are:

| Symbol | Constructor/field sequence |
| --- | --- |
| `WorkflowPayloadContract` | `role`, `owner_identity`, `payload_type_identity`, `schema_identity`, `codec_identity`, `representation_identity`, `media_type`, `maximum_byte_length` |
| `WorkflowInlinePayload` | `role`, `owner_identity`, `payload_type_identity`, `schema_identity`, `codec_identity`, `representation_identity`, `media_type`, `payload`, `byte_length`, `payload_sha256` |
| `WorkflowFiringBounds` | `maximum_input_count`, `maximum_output_count`, `maximum_evidence_count`, `maximum_input_bytes`, `maximum_output_bytes`, `maximum_total_bytes`, `maximum_reason_count` |
| `WorkflowFirerDescriptor` | `identity`, `implementation_identity`, `input_contracts`, `output_contracts`, `evidence_contracts`, `bounds`, `sdk_contract_version`; identity is supplied and version defaults to `0.1.0a1` |
| `WorkflowOccurrenceContext` | `definition_identity`, `net_instance_identity`, `transition_identity`, `predecessor_marking_identity`, `predecessor_revision`, `selected_binding_sha256`, `occurrence_identity`, `attempt_identity`, `attempt_ordinal` |
| `WorkflowTransitionFirerBinding` | derived `identity`, then `definition_identity`, `transition_identity`, `firer_identity`, `input_roles`, `output_roles`, `binding_version`; derived identity is excluded from the constructor |
| `WorkflowFiringRequest` | derived `identity`, then `context`, `binding_identity`, `firer_identity`, `inputs`, `sdk_contract_version`; derived identity is excluded and version defaults to `0.1.0a1` |
| `WorkflowFiringSucceeded` | derived `identity`, then `request_identity`, `occurrence_identity`, `attempt_identity`, `firer_identity`, `outputs`, `evidence`, `sdk_contract_version`; derived identity is excluded and version defaults to `0.1.0a1` |
| `WorkflowFiringRejected` | derived `identity`, then `request_identity`, `occurrence_identity`, `attempt_identity`, `firer_identity`, `reason_codes`, `evidence`, `sdk_contract_version`; derived identity is excluded and version defaults to `0.1.0a1` |
| `WorkflowFiringFailed` | derived `identity`, then `request_identity`, `occurrence_identity`, `attempt_identity`, `firer_identity`, `failure_codes`, `evidence`, `sdk_contract_version`; derived identity is excluded and version defaults to `0.1.0a1` |
| `WorkflowIntegrationManifest` | derived `identity`, then `integration_identity`, `package_name`, `package_version`, `distribution_sha256`, `sdk_contract_version`, `firer_descriptors`; derived identity is excluded and version is required |

`WorkflowFiringResult` is an abstract nominal base with no public constructor
state. `Firer` is abstract and has exact `descriptor` property,
`fire(*, request)`, and `_fire(*, request)` boundaries; `fire` is the concrete
non-overridable validator. `WorkflowIntegrationManifestProvider` is abstract
with `manifest()`. `WorkflowWorkerIntegration` is abstract with
`manifest_identity` and `firers()`.

The five concrete, non-subclassable codec classes each have constructor `()` and
exact `encode(value) -> bytes` / `decode(payload: bytes)` methods:

```text
WorkflowFirerDescriptorJsonCodec
WorkflowTransitionFirerBindingJsonCodec
WorkflowFiringRequestJsonCodec
WorkflowFiringResultJsonCodec
WorkflowIntegrationManifestJsonCodec
```

The authoritative detailed signature, validation, hard-limit, and exclusion
inventory remains
[`sdk/public_api.md`](../../architecture/projectkoios/workflow/sdk/public_api.md).

## Frozen canonical vectors

These vectors use the exact constructors in frozen test source SHA-256
`73a1263eea09b8a79c73d373477b23ed9f2fb0d2e6dd5a320fb53fd2ae1d1579`.
Each encoded value decoded to the exact nominal record and re-encoded to the
same bytes:

| Vector | Bytes | Encoded-byte SHA-256 |
| --- | ---: | --- |
| firer descriptor | 1,363 | `9ae2f3f0da76b64e4ab5e219474fe54598039d0425e44272584620faf5ade5f8` |
| transition binding | 406 | `c1195b2abaeaf5cbdc771805f942de32ec8d3b6d818819be5e7e6a1360cce088` |
| firing request | 1,142 | `eb08623bb3cb2aead28a5e2c1414dec4604b495a76b287a17e5be3e61aa2e41c` |
| firing succeeded | 1,260 | `9e3b724515c315118363794a0185fffe641d93bb1044a10a8b88f0421cceb52d` |
| firing rejected | 495 | `dd8f3391d7fc4fc05d50f745f9263269138016ddcd0162c3556c2fca006b2638` |
| firing failed | 493 | `86fa987c1fd1512df1d385c5facc52467f712d472aebbf49c9c289fc05c2bdab` |
| integration manifest | 1,702 | `23427751407a27c392a9a660c99ae4ac26474b1ce56c1399b742b028ac3bdcc7` |

The future compatibility test must reconstruct these vectors from the bound
test fixture, compare length and digest, decode, typed-reconstruct, re-encode,
and require byte equality. A digest match alone is insufficient.

## Validation result

The corrected wheel was reconstructed in `/tmp` from `git archive` of the exact
build-source pin using the fixed, locally cached builder versions. Its digest
and size matched the prior two-public-clone result exactly. A fresh isolated
Python 3.14 environment installed that wheel and `pytest==9.1.1` without network
access. Under `python -I`:

```text
standalone frozen SDK tests: 14 passed
installed distribution version: 0.1.0a1
root public names: WORKFLOW_SDK_CONTRACT_ID, WORKFLOW_SDK_VERSION
unconditional runtime dependencies: none
```

The tests cover exact public inventory, license policy, nominal ABC enforcement,
non-overridable firing validation, immutable/content-identified records,
correlation rejection, payload digest/path rejection, all canonical round trips,
strict malformed/duplicate/unknown/identity rejection, hard bounds, strict
Base64, non-subclassable codecs, and runtime-enforced integration ABCs.

## Slice 0 conclusion

The frozen alpha artifact, source, import/public inventory, record shapes,
canonical vectors, and validation outcomes are now sufficiently identified for
a carried-alpha non-regression gate. The next step is review of the separate
bounded Slice 1 request. Slice 1 remains unauthorized until the operator grants
that exact code scope after review.

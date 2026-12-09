# Workflow SDK `0.2.0a1` Mothership serialization

## Status

The unreleased SDK candidate uses Mothership's actual
`projectkoios.serialization` implementation. It does not maintain a parallel
SDK JSON framework. The earlier
`0.1.0a1` byte vectors remain historical evidence only and are not a
compatibility constraint because no external consumer was authorized to adopt
that candidate.

This change does not release the SDK, authorize owner adoption, or define a
network transport.

## Typed-record ownership

The pure firing records and their nominal identities inherit
`projectkoios.serialization.records.BaseTypedRecord`. Each record owns only:

- its exact typed mapping;
- reconstruction of nested nominal records;
- its domain validation; and
- verification of content-derived identities.

Mothership serialization owns:

- typed-value normalization;
- tuple and nested-record representation;
- duplicate-key rejection;
- UTF-8 JSON encoding and decoding;
- deterministic key ordering and formatting; and
- `to_dict`, `from_dict`, `to_json`, and `from_json` mechanics.

The SDK does not introduce a serializer hierarchy, registry, service locator,
runtime class-name dispatch, or compatibility alias.

## Records on the typed-record path

The `0.2.0a1` pure profile places these records on `BaseTypedRecord`:

- all pure-profile identities in `projectkoios.workflow.sdk.identities`;
- `WorkflowPayloadContract` and `WorkflowInlinePayload`;
- `WorkflowFiringBounds`;
- `WorkflowFirerDescriptor`;
- `WorkflowOccurrenceContext`;
- `WorkflowTransitionFirerBinding`;
- `WorkflowFiringRequest`;
- the three concrete firing-result variants; and
- `WorkflowIntegrationManifest`.

Task/Workflow candidate modules already delegate their canonical mapping bytes
to `projectkoios.serialization`. Further conversion of those existing candidate
records to `BaseTypedRecord` is a separate reviewed record-design change rather
than a second serialization implementation.

## Canonical typed JSON

`BaseTypedRecord.to_json()` delegates to `TypedJsonMappingSerializer`. The
canonical bytes are sorted, indented UTF-8 JSON with a terminal newline. Tuples
are preserved by explicit Mothership typed-value markers. Nested
`BaseTypedRecord` values are normalized through their typed mappings.

A decoder may accept semantically equivalent JSON formatting supported by the
Mothership deserializer. Re-encoding the reconstructed record produces the
single canonical Mothership representation. Exact canonical-input rejection
is not reimplemented in the SDK.

Public boundary codecs retain the SDK's document-size check before delegating to
record `from_json()` methods. Domain constructors then enforce collection,
string, integer, and payload-byte limits.

## Inline payload bytes

`WorkflowInlinePayload.payload` is represented in its typed mapping as padded
standard Base64. Decoding:

1. requires an ASCII string;
2. uses strict Base64 validation;
3. requires canonical padded spelling by re-encoding;
4. constructs the exact nominal payload record; and
5. revalidates `byte_length` and `payload_sha256` against the decoded bytes.

The SHA-256 covers raw owner payload bytes, not the Base64 text or surrounding
SDK document.

## Closed firing-result decoding

`WorkflowFiringResultJsonCodec` admits exactly these `outcome` values:

- `succeeded`;
- `rejected`; and
- `failed`.

It first deserializes one Mothership typed mapping, rejects unknown or missing
fields, selects one exact concrete result type through explicit branches, and
calls that type's `from_dict()`. It never resolves a Python class name or
consults a registry.

## Identity and digest separation

The SDK keeps three identities distinct:

1. logical record identity derived from a versioned semantic projection;
2. owner payload SHA-256 derived from raw owner bytes; and
3. an optional transport or retained-document digest derived outside the SDK
   record after canonical encoding.

A record never embeds its own encoded-document digest, transport-envelope
identity, credential, authority, machine path, or retention locator.

## Codec adapters

`projectkoios.workflow.sdk.serialization` retains concrete non-subclassable
adapters for the existing consumer call sites:

- `WorkflowFirerDescriptorJsonCodec`;
- `WorkflowTransitionFirerBindingJsonCodec`;
- `WorkflowFiringRequestJsonCodec`;
- `WorkflowFiringResultJsonCodec`; and
- `WorkflowIntegrationManifestJsonCodec`.

Except for closed-union result dispatch and the boundary size check, these are
thin adapters over `BaseTypedRecord.to_json()` and `from_json()`.

Effectful Task method descriptors, intents, and outcomes use the same standard
typed-record representation. Their owning records validate operation names,
implementation revision names, runtime correlation fields, and derived content
identities directly; they do not introduce a private codec family or one-field
identity wrapper hierarchy.

## Exclusions

This serialization contract does not define:

- RPC framing or a network protocol;
- schema negotiation or additive readers;
- unbounded or private payload transfer;
- host dispatch envelopes, queues, or effect-execution protocols;
- credentials, authority grants, or operational capabilities;
- serialization of live firers, callables, Python classes, CPN markings,
  clients, or persistence objects; or
- compatibility with the historical `0.1.0a1` bytes.

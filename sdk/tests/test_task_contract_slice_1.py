from __future__ import annotations

import ast
import hashlib
import inspect
import json
import sys
from collections.abc import Mapping
from dataclasses import FrozenInstanceError, fields
from pathlib import Path
from typing import cast

import pytest
from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.serialization.typed_values import SerializableValue
from projectkoios.workflow_sdk._task_contract_serialization import (
    decode_domain_payload_reference,
    decode_task_payload_contract_semantic,
    encode_domain_payload_reference,
    encode_task_payload_contract_semantic,
)
from projectkoios.workflow_sdk._task_contract_validation import (
    MAX_SIGNED_64,
    TASK_WORKFLOW_CONTRACT_VERSION,
)
from projectkoios.workflow_sdk.identities import (
    WorkflowDomainPayloadReferenceIdentity,
    WorkflowPayloadCodecIdentity,
    WorkflowPayloadOwnerIdentity,
    WorkflowPayloadRepresentationIdentity,
    WorkflowPayloadSchemaIdentity,
    WorkflowPayloadTypeIdentity,
    WorkflowTaskPayloadContractIdentity,
)
from projectkoios.workflow_sdk.payloads import (
    WorkflowDomainPayloadReference,
    WorkflowTaskPayloadContract,
)

_SDK_ROOT = Path(__file__).resolve().parents[1]
_TASK_PREFIX = "projectkoios.workflow.task-payload-contract:1:"
_REFERENCE_PREFIX = "projectkoios.workflow.payload-reference:1:"
_TYPED_JSON_SERIALIZER = TypedJsonMappingSerializer()


def _mothership_bytes(value: dict[str, object]) -> bytes:
    return _TYPED_JSON_SERIALIZER.serialize(
        cast(Mapping[str, SerializableValue], value)
    )


def _contract(**changes: object) -> WorkflowTaskPayloadContract:
    values: dict[str, object] = {
        "owner_identity": WorkflowPayloadOwnerIdentity("ingestion"),
        "payload_type_identity": WorkflowPayloadTypeIdentity("page-projection"),
        "schema_identity": WorkflowPayloadSchemaIdentity("ingestion.page:1"),
        "codec_identity": WorkflowPayloadCodecIdentity("ingestion.page-json:1"),
        "representation_identity": WorkflowPayloadRepresentationIdentity(
            "canonical-json:1"
        ),
        "media_type": "application/vnd.projectkoios.page+json",
        "maximum_owner_byte_length": 2**40,
        "contract_version": TASK_WORKFLOW_CONTRACT_VERSION,
    }
    values.update(changes)
    return WorkflowTaskPayloadContract(**values)  # type: ignore[arg-type]


def _reference(**changes: object) -> WorkflowDomainPayloadReference:
    values: dict[str, object] = {
        "payload_identity": "ingestion:page:42",
        "schema_identity": WorkflowPayloadSchemaIdentity("ingestion.page:1"),
        "media_type": "application/vnd.projectkoios.page+json",
        "sha256": "a" * 64,
        "byte_size": 4096,
        "artifact_identity": "artifact:sha256:" + "b" * 64,
    }
    values.update(changes)
    return WorkflowDomainPayloadReference(**values)  # type: ignore[arg-type]


def test_task_payload_contract_has_exact_role_free_fields_and_identity() -> None:
    value = _contract()
    assert [item.name for item in fields(value)] == [
        "identity",
        "owner_identity",
        "payload_type_identity",
        "schema_identity",
        "codec_identity",
        "representation_identity",
        "media_type",
        "maximum_owner_byte_length",
        "contract_version",
    ]
    assert "role" not in {item.name for item in fields(value)}
    assert "payload" not in {item.name for item in fields(value)}
    assert type(value.identity) is WorkflowTaskPayloadContractIdentity

    semantic_state = {
        "codec_identity": "ingestion.page-json:1",
        "contract_version": "0.2.0a1",
        "maximum_owner_byte_length": 2**40,
        "media_type": "application/vnd.projectkoios.page+json",
        "owner_identity": "ingestion",
        "payload_type_identity": "page-projection",
        "representation_identity": "canonical-json:1",
        "schema_identity": "ingestion.page:1",
    }
    expected = _mothership_bytes(semantic_state)
    assert expected.startswith(b'{\n  "codec_identity":')
    assert expected.endswith(b"\n}\n")
    assert encode_task_payload_contract_semantic(value) == expected
    assert value.identity.value == _TASK_PREFIX + hashlib.sha256(expected).hexdigest()
    assert decode_task_payload_contract_semantic(expected) == value


def test_domain_reference_retains_exactly_six_fields() -> None:
    value = _reference()
    assert [item.name for item in fields(value)] == [
        "payload_identity",
        "schema_identity",
        "media_type",
        "sha256",
        "byte_size",
        "artifact_identity",
    ]
    assert "identity" not in {item.name for item in fields(value)}
    assert "contract_version" not in {item.name for item in fields(value)}
    assert "owner_identity" not in {item.name for item in fields(value)}
    assert "codec_identity" not in {item.name for item in fields(value)}
    assert "payload" not in {item.name for item in fields(value)}

    expected = _mothership_bytes(
        {
            "artifact_identity": "artifact:sha256:" + "b" * 64,
            "byte_size": 4096,
            "media_type": "application/vnd.projectkoios.page+json",
            "payload_identity": "ingestion:page:42",
            "schema_identity": "ingestion.page:1",
            "sha256": "a" * 64,
        }
    )
    assert encode_domain_payload_reference(value) == expected
    assert value.identity.value == (
        _REFERENCE_PREFIX + hashlib.sha256(expected).hexdigest()
    )
    assert value.identity.value.removeprefix(_REFERENCE_PREFIX) != value.sha256
    assert decode_domain_payload_reference(expected) == value


def test_candidate_records_are_keyword_only_frozen_and_slotted() -> None:
    assert all(
        parameter.kind is inspect.Parameter.KEYWORD_ONLY
        for parameter in inspect.signature(
            WorkflowTaskPayloadContract
        ).parameters.values()
    )
    assert all(
        parameter.kind is inspect.Parameter.KEYWORD_ONLY
        for parameter in inspect.signature(
            WorkflowDomainPayloadReference
        ).parameters.values()
    )
    contract = _contract()
    reference = _reference()
    assert not hasattr(contract, "__dict__")
    assert not hasattr(reference, "__dict__")
    with pytest.raises(FrozenInstanceError):
        contract.media_type = "application/json"  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        reference.byte_size = 1  # type: ignore[misc]


def test_nominal_identity_classes_reject_cross_class_substitution() -> None:
    contract = _contract()
    reference = _reference()
    contract_digest = contract.identity.value.removeprefix(_TASK_PREFIX)
    reference_digest = reference.identity.value.removeprefix(_REFERENCE_PREFIX)
    other_identity = cast(
        object,
        WorkflowDomainPayloadReferenceIdentity(_REFERENCE_PREFIX + reference_digest),
    )
    assert (
        WorkflowTaskPayloadContractIdentity(_TASK_PREFIX + contract_digest)
        != other_identity
    )
    with pytest.raises(ValueError, match="exact domain prefix"):
        WorkflowTaskPayloadContractIdentity(_REFERENCE_PREFIX + reference_digest)
    with pytest.raises(ValueError, match="lowercase SHA-256"):
        WorkflowDomainPayloadReferenceIdentity(_REFERENCE_PREFIX + "A" * 64)


@pytest.mark.parametrize(
    ("field_name", "wrong_identity"),
    [
        ("owner_identity", WorkflowPayloadTypeIdentity("ingestion")),
        (
            "payload_type_identity",
            WorkflowPayloadOwnerIdentity("page-projection"),
        ),
        (
            "schema_identity",
            WorkflowPayloadCodecIdentity("ingestion.page:1"),
        ),
        (
            "codec_identity",
            WorkflowPayloadSchemaIdentity("ingestion.page-json:1"),
        ),
        (
            "representation_identity",
            WorkflowPayloadCodecIdentity("canonical-json:1"),
        ),
    ],
)
def test_task_contract_rejects_equal_string_wrong_nominal_class(
    field_name: str,
    wrong_identity: object,
) -> None:
    with pytest.raises(TypeError, match=field_name):
        _contract(**{field_name: wrong_identity})


def test_reference_rejects_equal_string_wrong_schema_identity_class() -> None:
    wrong_identity = WorkflowPayloadTypeIdentity("ingestion.page:1")
    with pytest.raises(TypeError, match="schema_identity"):
        _reference(schema_identity=wrong_identity)


def test_each_task_contract_semantic_mutation_changes_identity() -> None:
    original = _contract()
    mutations = (
        {"owner_identity": WorkflowPayloadOwnerIdentity("other")},
        {"payload_type_identity": WorkflowPayloadTypeIdentity("other")},
        {"schema_identity": WorkflowPayloadSchemaIdentity("other:1")},
        {"codec_identity": WorkflowPayloadCodecIdentity("other:1")},
        {"representation_identity": WorkflowPayloadRepresentationIdentity("other:1")},
        {"media_type": "application/json"},
        {"maximum_owner_byte_length": 2**40 + 1},
    )
    for changes in mutations:
        assert _contract(**changes).identity != original.identity


def test_each_reference_semantic_mutation_changes_identity() -> None:
    original = _reference()
    mutations = (
        {"payload_identity": "ingestion:page:43"},
        {"schema_identity": WorkflowPayloadSchemaIdentity("ingestion.page:2")},
        {"media_type": "application/json"},
        {"sha256": "c" * 64},
        {"byte_size": 4097},
        {"artifact_identity": "artifact:other"},
    )
    for changes in mutations:
        assert _reference(**changes).identity != original.identity


@pytest.mark.parametrize(
    ("field_name", "invalid", "error_type"),
    [
        ("maximum_owner_byte_length", True, TypeError),
        ("maximum_owner_byte_length", 0, ValueError),
        ("maximum_owner_byte_length", MAX_SIGNED_64 + 1, ValueError),
        ("contract_version", "0.2.0a2", ValueError),
        ("contract_version", 1, TypeError),
        ("media_type", "Application/JSON", ValueError),
        ("media_type", "application/json; charset=utf-8", ValueError),
    ],
)
def test_task_contract_rejects_invalid_scalars(
    field_name: str,
    invalid: object,
    error_type: type[Exception],
) -> None:
    with pytest.raises(error_type):
        _contract(**{field_name: invalid})


@pytest.mark.parametrize(
    ("field_name", "invalid", "error_type"),
    [
        ("payload_identity", b"payload", TypeError),
        ("payload_identity", "/tmp/payload", ValueError),
        ("payload_identity", "private/source.pdf", ValueError),
        ("payload_identity", "private\\source.pdf", ValueError),
        ("payload_identity", "payload\n", ValueError),
        ("artifact_identity", "file:/artifact", ValueError),
        ("artifact_identity", "private/source.pdf", ValueError),
        ("artifact_identity", "private\\source.pdf", ValueError),
        ("artifact_identity", "é", ValueError),
        ("schema_identity", "schema:1", TypeError),
        ("media_type", "text/plain", ValueError),
        ("media_type", "Application/JSON", ValueError),
        ("sha256", "A" * 64, ValueError),
        ("sha256", "a" * 63, ValueError),
        ("byte_size", True, TypeError),
        ("byte_size", 0, ValueError),
        ("byte_size", MAX_SIGNED_64 + 1, ValueError),
    ],
)
def test_reference_rejects_invalid_scalars(
    field_name: str,
    invalid: object,
    error_type: type[Exception],
) -> None:
    with pytest.raises(error_type):
        _reference(**{field_name: invalid})


def test_private_decoders_reject_noncanonical_and_closed_field_violations() -> None:
    contract_bytes = encode_task_payload_contract_semantic(_contract())
    reference_bytes = encode_domain_payload_reference(_reference())

    with pytest.raises(ValueError, match="exact canonical encoding"):
        decode_task_payload_contract_semantic(contract_bytes + b" ")
    with pytest.raises(ValueError, match="exact canonical encoding"):
        decode_domain_payload_reference(reference_bytes + b"\n")

    duplicate = reference_bytes.replace(
        b'  "artifact_identity":',
        b'  "artifact_identity": "duplicate",\n  "artifact_identity":',
        1,
    )
    with pytest.raises(ValueError, match="duplicate JSON object key"):
        decode_domain_payload_reference(duplicate)

    document = json.loads(contract_bytes)
    document["unknown"] = True
    unknown = json.dumps(
        document,
        ensure_ascii=True,
        allow_nan=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    with pytest.raises(ValueError, match="keys differ"):
        decode_task_payload_contract_semantic(unknown)

    document.pop("unknown")
    document.pop("codec_identity")
    missing = json.dumps(
        document,
        ensure_ascii=True,
        allow_nan=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    with pytest.raises(ValueError, match="keys differ"):
        decode_task_payload_contract_semantic(missing)


@pytest.mark.parametrize(
    "payload",
    [
        b"",
        b"\xef\xbb\xbf{}",
        b"\xff",
        b"x" * 4097,
    ],
)
def test_private_decoders_reject_invalid_document_boundaries(payload: bytes) -> None:
    with pytest.raises((TypeError, ValueError, json.JSONDecodeError)):
        decode_domain_payload_reference(payload)


def test_private_decoders_reject_boolean_as_integer() -> None:
    document = json.loads(encode_domain_payload_reference(_reference()))
    document["byte_size"] = True
    payload = json.dumps(
        document,
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    with pytest.raises(TypeError, match="byte_size must be an integer"):
        decode_domain_payload_reference(payload)


_ALLOWED_RELATIVE_MODULES = frozenset(
    {
        "_candidate_no_pickle",
        "_task_contract_serialization",
        "_task_contract_validation",
        "_validation",
        "identities",
        "payloads",
    }
)


def _assert_candidate_imports_closed(source: str) -> None:
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                is_standard_library = (
                    alias.name.partition(".")[0] in sys.stdlib_module_names
                )
                is_same_sdk = alias.name == "projectkoios.workflow_sdk" or (
                    alias.name.startswith("projectkoios.workflow_sdk.")
                )
                assert is_standard_library or is_same_sdk
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0:
                module = node.module or ""
                is_standard_library = (
                    module.partition(".")[0] in sys.stdlib_module_names
                )
                is_same_sdk = module == "projectkoios.workflow_sdk" or (
                    module.startswith("projectkoios.workflow_sdk.")
                )
                is_mothership_serialization = module.startswith(
                    "projectkoios.serialization."
                )
                assert is_standard_library or is_same_sdk or is_mothership_serialization
            else:
                assert node.level == 1
                assert node.module in _ALLOWED_RELATIVE_MODULES


def test_slice_one_candidate_imports_are_closed() -> None:
    paths = (
        "_candidate_no_pickle.py",
        "_task_contract_validation.py",
        "_task_contract_serialization.py",
        "identities.py",
        "payloads.py",
    )
    source_root = _SDK_ROOT / "src" / "python" / "projectkoios" / "workflow_sdk"
    for name in paths:
        _assert_candidate_imports_closed(
            (source_root / name).read_text(encoding="utf-8")
        )


def test_import_closure_rejects_escaping_relative_import() -> None:
    with pytest.raises(AssertionError):
        _assert_candidate_imports_closed(
            "from ...runtime.persistence import WorkflowRepository"
        )

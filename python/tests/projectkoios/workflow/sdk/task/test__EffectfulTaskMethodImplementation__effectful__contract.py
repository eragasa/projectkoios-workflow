"""Software verification for effectful Task implementation declarations."""

import hashlib
from dataclasses import replace

import pytest
from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer

from projectkoios.workflow.sdk.task.effectful import (
    EffectfulTaskMethodImplementationBounds,
    EffectfulTaskMethodImplementationDescriptor,
    EffectfulTaskMethodImplementationManifest,
)

pytestmark = pytest.mark.software_verification


def _bounds() -> EffectfulTaskMethodImplementationBounds:
    return EffectfulTaskMethodImplementationBounds(
        maximum_input_count=0,
        maximum_output_count=0,
        maximum_error_count=0,
        maximum_evidence_count=0,
        maximum_input_bytes=0,
        maximum_output_bytes=0,
        maximum_error_bytes=0,
        maximum_evidence_bytes=0,
        maximum_total_bytes=0,
        maximum_reason_count=0,
    )


def _descriptor() -> EffectfulTaskMethodImplementationDescriptor:
    return EffectfulTaskMethodImplementationDescriptor(
        operation_name="references.fetch-source",
        implementation_revision="references.fetch-source.v1",
        input_contracts=(),
        output_contracts=(),
        error_contracts=(),
        evidence_contracts=(),
        bounds=_bounds(),
    )


class TestEffectfulTaskMethodImplementation:
    """Own the immutable effectful implementation declaration contract."""

    def test__descriptor__round_trips_and_verifies_content_identity(self) -> None:
        descriptor = _descriptor()

        assert type(descriptor).from_json(descriptor.to_json()) == descriptor
        expected_identity: str = (
            "projectkoios.workflow."
            "effectful-task-method-implementation-descriptor:1:"
            + hashlib.sha256(
                TypedJsonMappingSerializer().serialize(
                    {
                        "operation_name": descriptor.operation_name,
                        "implementation_revision": descriptor.implementation_revision,
                        "input_contracts": descriptor.input_contracts,
                        "output_contracts": descriptor.output_contracts,
                        "error_contracts": descriptor.error_contracts,
                        "evidence_contracts": descriptor.evidence_contracts,
                        "bounds": descriptor.bounds,
                        "sdk_contract_version": descriptor.sdk_contract_version,
                    }
                )
            ).hexdigest()
        )
        assert descriptor.content_identity == expected_identity
        changed = replace(
            descriptor,
            implementation_revision="references.fetch-source.v2",
        )
        assert changed.content_identity != descriptor.content_identity

    def test__manifest__contains_exact_canonically_ordered_descriptors(self) -> None:
        descriptor = _descriptor()
        manifest = EffectfulTaskMethodImplementationManifest(
            package_name="projectkoios-references",
            package_version="1.0.0",
            distribution_sha256="a" * 64,
            descriptors=(descriptor,),
        )

        assert type(manifest).from_json(manifest.to_json()) == manifest
        assert manifest.descriptors == (descriptor,)

    def test__bounds__calls_base_typed_record_validation(self) -> None:
        with pytest.raises(TypeError, match="maximum_input_count"):
            EffectfulTaskMethodImplementationBounds(
                maximum_input_count=False,
                maximum_output_count=0,
                maximum_error_count=0,
                maximum_evidence_count=0,
                maximum_input_bytes=0,
                maximum_output_bytes=0,
                maximum_error_bytes=0,
                maximum_evidence_bytes=0,
                maximum_total_bytes=0,
                maximum_reason_count=0,
            )

    def test__manifest__rejects_noncanonical_descriptor_order(self) -> None:
        first = replace(
            _descriptor(),
            operation_name="references.fetch-source-a",
        )
        second = replace(
            _descriptor(),
            operation_name="references.fetch-source-b",
        )
        with pytest.raises(ValueError, match="canonically ordered"):
            EffectfulTaskMethodImplementationManifest(
                package_name="projectkoios-references",
                package_version="1.0.0",
                distribution_sha256="a" * 64,
                descriptors=tuple(
                    sorted(
                        (first, second),
                        key=lambda item: item.content_identity,
                        reverse=True,
                    )
                ),
            )

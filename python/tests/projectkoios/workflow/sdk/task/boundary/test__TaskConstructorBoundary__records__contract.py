"""Software verification for immutable Task constructor boundaries."""

import pytest

from projectkoios.workflow.sdk.cpn.names import CpnFragmentPortName
from projectkoios.workflow.sdk.identities import (
    WorkflowPayloadCodecIdentity,
    WorkflowPayloadOwnerIdentity,
    WorkflowPayloadRepresentationIdentity,
    WorkflowPayloadSchemaIdentity,
    WorkflowPayloadTypeIdentity,
)
from projectkoios.workflow.sdk.task.boundary.records import (
    TaskArgumentPort,
    TaskConstructorBoundary,
)
from projectkoios.workflow.sdk.task.payloads import WorkflowTaskPayloadContract

pytestmark = pytest.mark.software_verification


class TestTaskConstructorBoundary:
    """Own contract tests for ``TaskConstructorBoundary``."""

    @staticmethod
    def _payload_contract() -> WorkflowTaskPayloadContract:
        """Return one independently specified typed payload contract."""
        return WorkflowTaskPayloadContract(
            owner_identity=WorkflowPayloadOwnerIdentity("ingestion"),
            payload_type_identity=WorkflowPayloadTypeIdentity("request"),
            schema_identity=WorkflowPayloadSchemaIdentity("ingestion.request:1"),
            codec_identity=WorkflowPayloadCodecIdentity("ingestion.request-json:1"),
            representation_identity=WorkflowPayloadRepresentationIdentity(
                "canonical-json:1"
            ),
            media_type="application/vnd.projectkoios.request+json",
            maximum_owner_byte_length=4096,
            contract_version="0.2.0a1",
        )

    @classmethod
    def _boundary(cls) -> TaskConstructorBoundary:
        """Return one constructor with one ordered typed argument."""
        return TaskConstructorBoundary(
            arguments=(
                TaskArgumentPort(
                    role="request",
                    ordinal=0,
                    payload_contract=cls._payload_contract(),
                    port_name=CpnFragmentPortName("argument"),
                ),
            ),
            initial_control_port_name=CpnFragmentPortName("control"),
            admission_errors=(),
            contract_version="0.2.0a1",
        )

    def test_json__complete_boundary__round_trips_exact_record(self) -> None:
        """Standard typed JSON reconstructs the exact constructor boundary."""
        boundary = self._boundary()

        assert TaskConstructorBoundary.from_json(boundary.to_json()) == boundary

    def test_constructor__noncontiguous_arguments__rejects_order(self) -> None:
        """Argument ordinals must form complete zero-based canonical order."""
        argument = TaskArgumentPort(
            role="request",
            ordinal=1,
            payload_contract=self._payload_contract(),
            port_name=CpnFragmentPortName("argument"),
        )

        with pytest.raises(ValueError, match="contiguous canonical order"):
            TaskConstructorBoundary(
                arguments=(argument,),
                initial_control_port_name=CpnFragmentPortName("control"),
                admission_errors=(),
                contract_version="0.2.0a1",
            )

    def test_constructor__control_argument_overlap__rejects_port_alias(self) -> None:
        """The initial control port cannot alias an argument payload port."""
        boundary = self._boundary()

        with pytest.raises(ValueError, match="port names must be unique"):
            TaskConstructorBoundary(
                arguments=boundary.arguments,
                initial_control_port_name=boundary.arguments[0].port_name,
                admission_errors=(),
                contract_version=boundary.contract_version,
            )

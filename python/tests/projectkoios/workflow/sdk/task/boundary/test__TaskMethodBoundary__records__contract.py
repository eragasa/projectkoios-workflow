"""Software verification for immutable Task method boundaries."""

import hashlib
from collections.abc import Mapping

import pytest
from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.serialization.typed_values import SerializableValue

from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.workflow.sdk.cpn.names import CpnFragmentPortName
from projectkoios.workflow.sdk.identities import (
    WorkflowPayloadCodecIdentity,
    WorkflowPayloadOwnerIdentity,
    WorkflowPayloadRepresentationIdentity,
    WorkflowPayloadSchemaIdentity,
    WorkflowPayloadTypeIdentity,
)
from projectkoios.workflow.sdk.task.boundary.contracts import (
    TaskErrorContract,
    TaskPayloadResultContract,
    TaskUnitResultContract,
)
from projectkoios.workflow.sdk.task.boundary.records import (
    TaskArgumentPort,
    TaskErrorPort,
    TaskMethodBoundary,
    TaskMethodRouteKind,
    TaskResultPort,
)
from projectkoios.workflow.sdk.task.payloads import WorkflowTaskPayloadContract

pytestmark = pytest.mark.software_verification


class TestTaskMethodBoundary:
    """Own contract tests for ``TaskMethodBoundary``."""

    @staticmethod
    def _payload_contract() -> WorkflowTaskPayloadContract:
        """Return one independently specified typed payload contract."""
        return WorkflowTaskPayloadContract(
            owner_identity=WorkflowPayloadOwnerIdentity("simulations"),
            payload_type_identity=WorkflowPayloadTypeIdentity("calculation"),
            schema_identity=WorkflowPayloadSchemaIdentity("simulations.calculation:1"),
            codec_identity=WorkflowPayloadCodecIdentity(
                "simulations.calculation-json:1"
            ),
            representation_identity=WorkflowPayloadRepresentationIdentity(
                "canonical-json:1"
            ),
            media_type="application/vnd.projectkoios.calculation+json",
            maximum_owner_byte_length=4096,
            contract_version="0.2.0a1",
        )

    @classmethod
    def _boundary(cls) -> TaskMethodBoundary:
        """Return one pure method with payload result and one closed error."""
        payload_contract = cls._payload_contract()
        return TaskMethodBoundary(
            method_name="calculate",
            arguments=(
                TaskArgumentPort(
                    role="request",
                    ordinal=0,
                    payload_contract=payload_contract,
                    port_name=CpnFragmentPortName("argument"),
                ),
            ),
            request_port_name=CpnFragmentPortName("request"),
            transition_name=CpnTransitionName("calculate"),
            result=TaskResultPort(
                contract=TaskPayloadResultContract(payload_contract=payload_contract),
                port_name=CpnFragmentPortName("result"),
            ),
            errors=(
                TaskErrorPort(
                    contract=TaskErrorContract(
                        error_code="invalid-request",
                        payload_contract=payload_contract,
                        contract_version="0.2.0a1",
                    ),
                    port_name=CpnFragmentPortName("error"),
                ),
            ),
            route_kind=TaskMethodRouteKind.PURE,
            contract_version="0.2.0a1",
        )

    def test_identity__semantic_state__uses_standard_canonical_serialization(
        self,
    ) -> None:
        """The identity hashes the explicit semantic mapping exactly once."""
        boundary = self._boundary()
        semantic: Mapping[str, SerializableValue] = {
            "method_name": boundary.method_name,
            "arguments": boundary.arguments,
            "request_port_name": boundary.request_port_name,
            "transition_name": boundary.transition_name,
            "result": boundary.result,
            "errors": boundary.errors,
            "route_kind": "PURE",
            "contract_version": "0.2.0a1",
        }
        canonical = TypedJsonMappingSerializer().serialize(semantic)
        expected = (
            "projectkoios.workflow.task-method-boundary:1:"
            + hashlib.sha256(canonical).hexdigest()
        )

        assert boundary.identity.value == expected

    def test_json__complete_boundary__round_trips_exact_record(self) -> None:
        """Standard typed JSON reconstructs the complete closed method union."""
        boundary = self._boundary()

        assert TaskMethodBoundary.from_json(boundary.to_json()) == boundary

    def test_constructor__unit_result_without_port__rejects_missing_completion(
        self,
    ) -> None:
        """A unit result still requires one terminal success port."""
        with pytest.raises(TypeError, match="port_name"):
            TaskResultPort(
                contract=TaskUnitResultContract(contract_version="0.2.0a1"),
                port_name=None,  # type: ignore[arg-type]
            )

    def test_constructor__duplicate_ports__rejects_overlapping_boundaries(self) -> None:
        """Request, argument, result, and error ports remain disjoint."""
        boundary = self._boundary()

        with pytest.raises(ValueError, match="port names must be unique"):
            TaskMethodBoundary(
                method_name=boundary.method_name,
                arguments=boundary.arguments,
                request_port_name=boundary.arguments[0].port_name,
                transition_name=boundary.transition_name,
                result=boundary.result,
                errors=boundary.errors,
                route_kind=boundary.route_kind,
                contract_version=boundary.contract_version,
            )

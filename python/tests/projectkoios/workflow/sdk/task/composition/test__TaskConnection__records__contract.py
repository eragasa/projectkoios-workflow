"""Software verification for immutable Task composition connections."""

import pytest

from projectkoios.petrinet.cpn.color.name import CpnColorName
from projectkoios.petrinet.cpn.definition.name import (
    CpnDefinitionName,
)
from projectkoios.petrinet.cpn.definitions import (
    CpnColorDefinition,
    CpnDefinition,
    CpnPlaceDefinition,
)
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.values import CpnValueKind
from projectkoios.workflow.sdk.cpn.fragment import CpnFragment
from projectkoios.workflow.sdk.cpn.names import CpnFragmentPortName
from projectkoios.workflow.sdk.cpn.port import CpnFragmentPort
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
from projectkoios.workflow.sdk.task.composition.records import (
    TaskConnection,
    TaskExitReference,
    TaskExport,
    TaskInputReference,
)
from projectkoios.workflow.sdk.task.payloads import WorkflowTaskPayloadContract
from projectkoios.workflow.sdk.task.source import Task

pytestmark = pytest.mark.software_verification


class TestTaskConnection:
    """Own contract tests for ``TaskConnection`` and Task composition."""

    @staticmethod
    def _fragment(
        *,
        name: str,
        entry_names: tuple[str, ...],
        exit_names: tuple[str, ...],
    ) -> CpnFragment:
        """Return one structurally valid port-only CPN fragment."""
        color_name = CpnColorName("payload")
        place_names = tuple(sorted(set(entry_names + exit_names)))
        definition = CpnDefinition(
            CpnDefinitionName(name),
            (CpnColorDefinition(color_name, (CpnValueKind.STRING,)),),
            tuple(
                CpnPlaceDefinition(
                    CpnPlaceName(place_name),
                    (color_name,),
                )
                for place_name in place_names
            ),
            (),
            (),
            (),
        )
        return CpnFragment(
            definition=definition,
            entry_ports=tuple(
                CpnFragmentPort(
                    name=CpnFragmentPortName(port_name),
                    place_name=CpnPlaceName(port_name),
                    color_name=color_name,
                )
                for port_name in entry_names
            ),
            exit_ports=tuple(
                CpnFragmentPort(
                    name=CpnFragmentPortName(port_name),
                    place_name=CpnPlaceName(port_name),
                    color_name=color_name,
                )
                for port_name in exit_names
            ),
            contract_version="0.2.0a1",
        )

    @staticmethod
    def _payload_contract(
        schema_identity: str = "tests.request:1",
    ) -> WorkflowTaskPayloadContract:
        """Return one exact shared payload contract for direct composition."""
        return WorkflowTaskPayloadContract(
            owner_identity=WorkflowPayloadOwnerIdentity("tests"),
            payload_type_identity=WorkflowPayloadTypeIdentity("request"),
            schema_identity=WorkflowPayloadSchemaIdentity(schema_identity),
            codec_identity=WorkflowPayloadCodecIdentity("tests.request-json:1"),
            representation_identity=WorkflowPayloadRepresentationIdentity(
                "canonical-json:1"
            ),
            media_type="application/vnd.projectkoios.test-request+json",
            maximum_owner_byte_length=4096,
            contract_version="0.2.0a1",
        )

    @classmethod
    def _constructor(
        cls,
        *argument_names: str,
        schema_identity: str = "tests.request:1",
    ) -> TaskConstructorBoundary:
        """Return one constructor declaring payload inputs and control exit."""
        return TaskConstructorBoundary(
            arguments=tuple(
                TaskArgumentPort(
                    role=name,
                    ordinal=ordinal,
                    payload_contract=cls._payload_contract(schema_identity),
                    port_name=CpnFragmentPortName(name),
                )
                for ordinal, name in enumerate(argument_names)
            ),
            initial_control_port_name=CpnFragmentPortName("control"),
            admission_errors=(),
            contract_version="0.2.0a1",
        )

    @classmethod
    def _child(
        cls,
        *,
        schema_identity: str = "tests.request:1",
    ) -> Task:
        """Return one child with one external input and one result exit."""
        return Task(
            task_id="child-task",
            title="Child Task",
            objective="Produce one result.",
            inputs=("request",),
            outputs=("result",),
            acceptance=("The result exit is available.",),
            non_goals=("This Task does not perform runtime work.",),
            fragment=cls._fragment(
                name="child-task",
                entry_names=("request",),
                exit_names=("control",),
            ),
            constructor_boundary=cls._constructor(
                "request", schema_identity=schema_identity
            ),
            method_boundaries=(),
            tasks={},
        )

    @classmethod
    def _parent(cls) -> Task:
        """Return one parent connecting its input and output to one child."""
        child = cls._child()
        connection = TaskConnection(
            source=TaskInputReference(
                task_name=None,
                port_name=CpnFragmentPortName("request"),
            ),
            target=TaskInputReference(
                task_name="child",
                port_name=CpnFragmentPortName("request"),
            ),
        )
        export = TaskExport(
            source=TaskExitReference(
                task_name="child",
                port_name=CpnFragmentPortName("control"),
            ),
            target=TaskExitReference(
                task_name=None,
                port_name=CpnFragmentPortName("control"),
            ),
        )
        return Task(
            task_id="parent-task",
            title="Parent Task",
            objective="Compose one child.",
            inputs=("request",),
            outputs=("result",),
            acceptance=("The child boundary is connected.",),
            non_goals=("This Task does not execute the child.",),
            fragment=cls._fragment(
                name="parent-task",
                entry_names=("request",),
                exit_names=("control",),
            ),
            constructor_boundary=cls._constructor("request"),
            method_boundaries=(),
            connections=(connection,),
            exports=(export,),
            tasks={"child": child},
        )

    def test_json__connection__round_trips_closed_source_union(self) -> None:
        """Standard typed JSON retains source and target nominal references."""
        connection = self._parent().connections[0]

        assert TaskConnection.from_json(connection.to_json()) == connection

    def test_task_mapping__composed_parent__round_trips_connections(self) -> None:
        """Task mapping reconstruction retains child connections and exports."""
        parent = self._parent()

        assert Task.from_mapping(values=parent.to_mapping()) == parent

    def test_constructor__containing_task_target__rejects_invalid_binding(self) -> None:
        """A connection target must identify a parent-local child Task."""
        with pytest.raises(ValueError, match="target must identify a child"):
            TaskConnection(
                source=TaskInputReference(
                    task_name=None,
                    port_name=CpnFragmentPortName("request"),
                ),
                target=TaskInputReference(
                    task_name=None,
                    port_name=CpnFragmentPortName("request"),
                ),
            )

    def test_task__different_payload_contracts__rejects_direct_connection(
        self,
    ) -> None:
        """Direct composition never infers compatibility between contracts."""
        child = self._child(schema_identity="tests.other-request:1")
        connection = TaskConnection(
            source=TaskInputReference(
                task_name=None,
                port_name=CpnFragmentPortName("request"),
            ),
            target=TaskInputReference(
                task_name="child",
                port_name=CpnFragmentPortName("request"),
            ),
        )
        export = TaskExport(
            source=TaskExitReference(
                task_name="child",
                port_name=CpnFragmentPortName("control"),
            ),
            target=TaskExitReference(
                task_name=None,
                port_name=CpnFragmentPortName("control"),
            ),
        )

        with pytest.raises(ValueError, match="payload contracts differ"):
            Task(
                task_id="parent-task",
                title="Parent Task",
                objective="Reject implicit payload conversion.",
                inputs=("request",),
                outputs=("result",),
                acceptance=("Only exact contracts connect directly.",),
                non_goals=("This Task does not adapt payloads.",),
                fragment=self._fragment(
                    name="parent-task",
                    entry_names=("request",),
                    exit_names=("control",),
                ),
                constructor_boundary=self._constructor("request"),
                method_boundaries=(),
                connections=(connection,),
                exports=(export,),
                tasks={"child": child},
            )

    def test_task__missing_child_input_binding__rejects_incomplete_composition(
        self,
    ) -> None:
        """Every child entry port requires exactly one immutable source binding."""
        child = self._child()

        with pytest.raises(ValueError, match="every child entry port"):
            Task(
                task_id="parent-task",
                title="Parent Task",
                objective="Compose one child.",
                inputs=("request",),
                outputs=("result",),
                acceptance=("The child boundary is connected.",),
                non_goals=("This Task does not execute the child.",),
                fragment=self._fragment(
                    name="parent-task",
                    entry_names=("request",),
                    exit_names=("control",),
                ),
                constructor_boundary=self._constructor("request"),
                method_boundaries=(),
                tasks={"child": child},
            )

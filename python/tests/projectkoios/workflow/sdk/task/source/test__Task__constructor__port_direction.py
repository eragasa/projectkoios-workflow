"""Verify Task composition against declared fragment port directions.

Notes
-----
Software verification of immutable source graphs only. No compiler, scheduler,
owner invocation or runtime marking is involved.
"""

from __future__ import annotations

import dataclasses

import pytest

import projectkoios.petrinet.cpn.color.name as colors
import projectkoios.petrinet.cpn.definition.name as nets
import projectkoios.petrinet.cpn.definitions as definitions
import projectkoios.petrinet.cpn.expressions as expressions
import projectkoios.petrinet.cpn.place.name as places
import projectkoios.petrinet.cpn.transition.name as transitions
import projectkoios.petrinet.cpn.values as values
import projectkoios.workflow.sdk.cpn.fragment as fragment
import projectkoios.workflow.sdk.cpn.names as names
import projectkoios.workflow.sdk.cpn.port as ports
import projectkoios.workflow.sdk.task.boundary.contracts as contracts
import projectkoios.workflow.sdk.task.boundary.records as boundaries
import projectkoios.workflow.sdk.task.composition.records as edges
import projectkoios.workflow.sdk.task.source as source

pytestmark = pytest.mark.software_verification

_REQUEST: names.CpnFragmentPortName = names.CpnFragmentPortName(value="request")
_READY: names.CpnFragmentPortName = names.CpnFragmentPortName(value="ready")
_RESULT: names.CpnFragmentPortName = names.CpnFragmentPortName(value="result")


class TestTask:
    """Check that compatible control ports are not directionally interchangeable.

    Notes
    -----
    All three ports have the same color and no payload. Each negative case
    changes one reference while preserving scope, existence and compatibility.
    """

    @pytest.fixture
    def parent(self) -> source.Task:
        """Compose two occurrences of a single control-only Task.

        Returns
        -------
        source.Task
            Fresh immutable graph forwarding a request through two children
            and exporting the second result to the containing Task.

        Notes
        -----
        The fragment explicitly places request on entry and ready and result
        on exit. The control-only method needs no executable transition logic.
        """
        version: str = "0.2.0a1"
        color: colors.CpnColorName = colors.CpnColorName(value="control")
        run: transitions.CpnTransitionName = transitions.CpnTransitionName(value="run")
        declared: tuple[ports.CpnFragmentPort, ...] = tuple(
            ports.CpnFragmentPort(
                name=name,
                place_name=places.CpnPlaceName(value=name.value),
                color_name=color,
            )
            for name in (_REQUEST, _READY, _RESULT)
        )
        leaf: source.Task = source.Task(
            task_id="operation",
            title="Operation",
            objective="Declare compatible control ports.",
            inputs=(),
            outputs=(),
            acceptance=("Only declared port directions are used.",),
            non_goals=("No Task is executed.",),
            fragment=fragment.CpnFragment(
                definition=definitions.CpnDefinition(
                    name=nets.CpnDefinitionName(value="operation"),
                    colors=(
                        definitions.CpnColorDefinition(
                            name=color, allowed_value_kinds=(values.CpnValueKind.NONE,)
                        ),
                    ),
                    places=tuple(
                        definitions.CpnPlaceDefinition(
                            name=port.place_name, allowed_color_names=(color,)
                        )
                        for port in declared
                    ),
                    transitions=(
                        definitions.CpnTransitionDefinition(
                            name=run,
                            input_variable_names=(),
                            external_output_variable_names=(),
                            guard=expressions.CpnGuardExpression(
                                operator=expressions.CpnGuardOperator.TRUE
                            ),
                        ),
                    ),
                    arcs=(),
                    transition_priority=(run,),
                ),
                entry_ports=declared[:1],
                exit_ports=declared[1:],
                contract_version=version,
            ),
            constructor_boundary=boundaries.TaskConstructorBoundary(
                arguments=(),
                initial_control_port_name=_READY,
                admission_errors=(),
                contract_version=version,
            ),
            method_boundaries=(
                boundaries.TaskMethodBoundary(
                    method_name="run",
                    arguments=(),
                    request_port_name=_REQUEST,
                    transition_name=run,
                    result=boundaries.TaskResultPort(
                        contract=contracts.TaskUnitResultContract(
                            contract_version=version
                        ),
                        port_name=_RESULT,
                    ),
                    errors=(),
                    route_kind=boundaries.TaskMethodRouteKind.PURE,
                    contract_version=version,
                ),
            ),
        )
        return dataclasses.replace(
            leaf,
            task_id="parent",
            tasks={"first": leaf, "second": leaf},
            connections=(
                edges.TaskConnection(
                    source=edges.TaskInputReference(task_name=None, port_name=_REQUEST),
                    target=edges.TaskInputReference(
                        task_name="first", port_name=_REQUEST
                    ),
                ),
                edges.TaskConnection(
                    source=edges.TaskExitReference(
                        task_name="first", port_name=_RESULT
                    ),
                    target=edges.TaskInputReference(
                        task_name="second", port_name=_REQUEST
                    ),
                ),
            ),
            exports=(
                edges.TaskExport(
                    source=edges.TaskExitReference(
                        task_name="second", port_name=_RESULT
                    ),
                    target=edges.TaskExitReference(task_name=None, port_name=_RESULT),
                ),
            ),
        )

    @pytest.mark.parametrize(
        ("reference", "direction"),
        (
            pytest.param(
                edges.TaskInputReference(task_name=None, port_name=_READY),
                "entry port",
                id="parent-exit-as-input",
            ),
            pytest.param(
                edges.TaskExitReference(task_name=None, port_name=_REQUEST),
                "exit port",
                id="parent-entry-as-exit",
            ),
            pytest.param(
                edges.TaskExitReference(task_name="first", port_name=_REQUEST),
                "exit port",
                id="child-entry-as-exit",
            ),
        ),
    )
    def test__constructor__misdirected_connection_source__rejects_edge(
        self,
        *,
        parent: source.Task,
        reference: edges.TaskInputReference | edges.TaskExitReference,
        direction: str,
    ) -> None:
        """Reject a connection whose source names the opposite port direction.

        Parameters
        ----------
        parent
            Valid composition with both child entries bound exactly once.
        reference
            Misdirected source for the second child, keeping its target intact.
        direction
            Direction required by the nominal reference, not by its color.

        Notes
        -----
        Reconstruct the parent and require a direction-specific ValueError.
        This does not check reachability or the availability of a control token.
        """
        first, second = parent.connections
        changed: edges.TaskConnection = dataclasses.replace(second, source=reference)
        with pytest.raises(expected_exception=ValueError, match=direction):
            dataclasses.replace(parent, connections=(first, changed))

    @pytest.mark.parametrize(
        ("origin", "destination"),
        (
            pytest.param(
                edges.TaskExitReference(task_name="second", port_name=_REQUEST),
                _RESULT,
                id="child-entry-as-export-source",
            ),
            pytest.param(
                edges.TaskExitReference(task_name=None, port_name=_REQUEST),
                _RESULT,
                id="parent-entry-as-export-source",
            ),
            pytest.param(
                edges.TaskExitReference(task_name="second", port_name=_RESULT),
                _REQUEST,
                id="parent-entry-as-export-target",
            ),
        ),
    )
    def test__constructor__entry_on_either_side_of_export__rejects_edge(
        self,
        *,
        parent: source.Task,
        origin: edges.TaskExitReference,
        destination: names.CpnFragmentPortName,
    ) -> None:
        """Require an exit at both ends of a Task export.

        Parameters
        ----------
        parent
            Valid graph with an existing export and no unbound child inputs.
        origin
            Parent or child reference for the exported value.
        destination
            Containing Task port receiving the export.

        Notes
        -----
        Exactly one endpoint names the request entry. Require ValueError for
        that direction, not a missing port, mismatched color or duplicate edge.
        """
        export: edges.TaskExport = edges.TaskExport(
            source=origin,
            target=edges.TaskExitReference(task_name=None, port_name=destination),
        )
        with pytest.raises(expected_exception=ValueError, match="exit port"):
            dataclasses.replace(parent, exports=(export,))

    def test__constructor__parent_exit_sources__preserves_declared_edges(
        self, *, parent: source.Task
    ) -> None:
        """Allow the containing Task's control exit as an explicit exit source.

        Parameters
        ----------
        parent
            Graph already using a parent input and a sibling exit as sources.

        Notes
        -----
        Feeding a child entry and exporting to another parent exit are legal
        uses of ready. Verify the retained references, not execution behavior.
        """
        ready: edges.TaskExitReference = edges.TaskExitReference(
            task_name=None, port_name=_READY
        )
        first, second = parent.connections
        composed: source.Task = dataclasses.replace(
            parent,
            connections=(dataclasses.replace(first, source=ready), second),
            exports=(dataclasses.replace(parent.exports[0], source=ready),),
        )
        assert composed.connections[0].source == ready
        assert composed.exports[0].source == ready
        assert source.Task.from_mapping(values=composed.to_mapping()) == composed

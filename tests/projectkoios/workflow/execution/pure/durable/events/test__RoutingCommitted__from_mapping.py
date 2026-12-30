"""Verify nominal routing assignments before event serialization."""

from __future__ import annotations

import pytest
from projectkoios.petrinet.cpn.binding import state
from projectkoios.petrinet.cpn.transition import name
from projectkoios.workflow.execution.pure.durable import events


class TestRoutingCommitted:
    """Check the selected binding at the durable routing boundary."""

    def test__from_mapping__derived_assignment__rejects_before_append(
        self,
    ) -> None:
        """Reject a nominal binding containing a noncanonical assignment.

        The subclass adds no data. Its wire would be indistinguishable from
        the base assignment, but the reconstructed proposal would differ.
        """

        class DerivedAssignment(state.BindingVariableState):
            """Stand in for an assignment whose type is lost on readback."""

            __slots__ = ()

        selected: state.BindingState = state.BindingState(
            transition_name=name.CpnTransitionName(value="move"),
            variables=(
                DerivedAssignment.from_mapping(
                    values={"variable": "n", "kind": "integer", "value": 1}
                ),
            ),
        )
        with pytest.raises(expected_exception=TypeError, match="assignment"):
            events.RoutingCommitted.from_mapping(
                values={
                    "selected_binding": selected,
                    "selection_identity": "4" * 64,
                    "firing_identity": "5" * 64,
                    "successor_marking_identifier": "mark",
                }
            )

"""Check settlement shape independently of scheduling policy."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from projectkoios.petrinet.cpn.marking import state
from projectkoios.serialization import typed_values
from projectkoios.workflow.execution.pure import records
from projectkoios.workflow.execution.pure.durable import observations

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure.durable import conftest


class TestSettledObservation:
    """Final marking contents cannot substitute for a settlement envelope."""

    def test__from_mapping__terminal_marking__requires_settlement_head(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
    ) -> None:
        """Reject the exact completed predecessor as a settlement claim.

        Parameters
        ----------
        replay_examples
            One request, one commit and one completion. The two last events
            agree on marking, revision and ordinal of the next Task.
        """
        example: conftest.ReplayExample = (
            replay_examples.start()
            .request()
            .commit()
            .settle(kind=records.WorkflowPureResultKind.COMPLETED)
        )
        admission, request, commit, settlement = example.prefix
        values: dict[str, typed_values.SerializableValue] = {
            "outcome": "settled",
            "start": admission,
            "head": settlement,
            "marking": state.CpnMarkingState(marking=example.marking),
            "task_events": (request, commit),
        }
        owner: type[observations.SettledObservation] = (
            observations.SettledObservation
        )
        valid: observations.SettledObservation = owner.from_mapping(
            values=values
        )
        assert valid.to_dict() == values
        assert valid.settlement == settlement.payload
        with pytest.raises(expected_exception=ValueError, match="outcome"):
            owner.from_mapping(values={**values, "head": commit})
        with pytest.raises(expected_exception=ValueError, match="outcome"):
            observations.InProgressObservation.from_mapping(
                values={**values, "outcome": "in_progress"}
            )

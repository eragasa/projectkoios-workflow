"""Check local observation shape separately from semantic replay."""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING

import pytest
from projectkoios.petrinet.cpn.marking import state
from projectkoios.serialization import typed_values
from projectkoios.workflow.execution.pure.durable import observations

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure.durable import conftest


class TestInProgressObservation:
    """Rebuild compact progress from exact envelopes, never inline Tasks."""

    @pytest.mark.parametrize(
        argnames="change",
        argvalues=[
            pytest.param("missing", id="missing-commit"),
            pytest.param("reversed", id="reversed-pair"),
            pytest.param("head", id="unlinked-pending-head"),
            pytest.param("extra", id="untrusted-ordinal"),
            pytest.param("tag", id="substituted-settlement-tag"),
            pytest.param("marking", id="wrong-successor"),
        ],
    )
    def test__from_mapping__pending_second_task__checks_local_links(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
        change: str,
    ) -> None:
        """Construct the wire fields independently of the observation encoder.

        Parameters
        ----------
        replay_examples, change
            A committed and a pending Task. Alter exactly one field in an
            otherwise complete mapping; no route separates the two requests.
        """
        example: conftest.ReplayExample = (
            replay_examples.start(copies=2).request().commit().request()
        )
        admission, request, commit, head = example.prefix
        values: dict[str, typed_values.SerializableValue] = {
            "outcome": "in_progress",
            "start": admission,
            "head": head,
            "marking": state.CpnMarkingState(marking=example.marking),
            "task_events": (request, commit),
        }
        owner: type[observations.InProgressObservation] = (
            observations.InProgressObservation
        )
        valid: observations.InProgressObservation = owner.from_mapping(
            values=values
        )
        assert valid.to_dict() == values
        assert valid.pending_request == head
        assert valid.state.next_task_step_ordinal == 1
        if change == "missing":
            values["task_events"] = (request,)
        elif change == "reversed":
            values["task_events"] = (commit, request)
        elif change == "head":
            values["head"] = dataclasses.replace(
                head, predecessor_event_digest=request.digest
            )
        elif change == "extra":
            values["ordinal"] = 2
        elif change == "tag":
            values["outcome"] = "settled"
        else:
            values["marking"] = state.CpnMarkingState(
                marking=replay_examples.start().marking
            )
        with pytest.raises(expected_exception=ValueError):
            owner.from_mapping(values=values)

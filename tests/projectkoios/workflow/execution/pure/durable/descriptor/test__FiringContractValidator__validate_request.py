"""Body-free validation of compiler-selected input contract fields."""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING

import pytest
from projectkoios.workflow.execution.pure.durable import (
    descriptor,
    events,
    firing,
)
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk import payloads

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure import _support
    from tests.projectkoios.workflow.execution.pure.durable import conftest


class TestFiringContractValidator:
    """A valid request commitment cannot authorize a different descriptor."""

    @pytest.mark.parametrize(
        argnames="change",
        argvalues=[
            pytest.param("owner_identity", id="owner"),
            pytest.param("payload_type_identity", id="type"),
            pytest.param("schema_identity", id="schema"),
            pytest.param("codec_identity", id="codec"),
            pytest.param("representation_identity", id="representation"),
            pytest.param("media_type", id="media"),
            pytest.param("maximum_byte_length", id="role-overflow"),
            pytest.param("role", id="unknown-role"),
            pytest.param("order", id="reversed-roles"),
            pytest.param("missing", id="missing-final-role"),
        ],
    )
    def test__validate_request__input_contracts__check_every_field_in_order(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
        change: str,
    ) -> None:
        """Check exact limits, then vary one contract in a two-input example.

        Parameters
        ----------
        replay_examples, change
            Use SDK descriptors directly, not fabricated compiler bindings.
            Each input is two bytes and fits its contract exactly. Keep the
            same valid SDK digest while varying the selected constraints.
        """
        fixture: _support.PureExecutionFixture = replay_examples.fixture
        first: payloads.WorkflowInlinePayload = dataclasses.replace(
            fixture.output_payload(), role="first"
        )
        second: payloads.WorkflowInlinePayload = dataclasses.replace(
            first, role="second"
        )
        start: conftest.ReplayExample = replay_examples.start()
        request: events.EventPayload = start.request(
            inputs=(first, second)
        ).head.payload
        assert type(request) is firing.TaskRequested
        original: sdk.WorkflowFirerDescriptor = (
            start.plan.execution_plan.task_implementation_bindings[
                0
            ].firer_descriptor
        )
        left: payloads.WorkflowPayloadContract = fixture.output_contract(
            output=first
        )
        right: payloads.WorkflowPayloadContract = fixture.output_contract(
            output=second
        )
        selected: sdk.WorkflowFirerDescriptor = dataclasses.replace(
            original,
            input_contracts=(left, right),
            bounds=dataclasses.replace(
                original.bounds,
                maximum_input_count=2,
                maximum_input_bytes=4,
                maximum_total_bytes=4,
            ),
        )
        descriptor.FiringContractValidator(
            descriptor=selected
        ).validate_request(request=request)
        if change == "missing":
            altered: events.EventPayload = start.request(
                inputs=(first,)
            ).head.payload
            assert type(altered) is firing.TaskRequested
            request = altered
        elif change == "order":
            selected = dataclasses.replace(
                selected, input_contracts=(right, left)
            )
        else:
            if change == "maximum_byte_length":
                left = dataclasses.replace(left, maximum_byte_length=1)
            elif change == "media_type":
                left = dataclasses.replace(left, media_type="text/plain")
            elif change == "role":
                left = dataclasses.replace(left, role="other")
            elif change == "owner_identity":
                left = dataclasses.replace(
                    left,
                    owner_identity=dataclasses.replace(
                        left.owner_identity, value="other"
                    ),
                )
            elif change == "payload_type_identity":
                left = dataclasses.replace(
                    left,
                    payload_type_identity=dataclasses.replace(
                        left.payload_type_identity, value="other"
                    ),
                )
            elif change == "schema_identity":
                left = dataclasses.replace(
                    left,
                    schema_identity=dataclasses.replace(
                        left.schema_identity, value="other"
                    ),
                )
            elif change == "codec_identity":
                left = dataclasses.replace(
                    left,
                    codec_identity=dataclasses.replace(
                        left.codec_identity, value="other"
                    ),
                )
            else:
                left = dataclasses.replace(
                    left,
                    representation_identity=dataclasses.replace(
                        left.representation_identity, value="other"
                    ),
                )
            selected = dataclasses.replace(
                selected, input_contracts=(left, right)
            )
        with pytest.raises(expected_exception=ValueError, match="payload"):
            descriptor.FiringContractValidator(
                descriptor=selected
            ).validate_request(request=request)

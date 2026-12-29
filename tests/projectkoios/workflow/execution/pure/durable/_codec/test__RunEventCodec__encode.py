"""Software verification of RunEventCodec encoding and transport limits.

Synthetic records establish byte compatibility, not stream history, storage
availability, owner behavior or scientific correctness.
"""

from __future__ import annotations

import dataclasses
import pathlib

import pytest
from projectkoios.petrinet.cpn.binding import state
from projectkoios.serialization import mapping_json
from projectkoios.workflow.execution.pure.durable import _codec, events

_RESOURCES: pathlib.Path = pathlib.Path(
    "tests/projectkoios/workflow/execution/pure/durable/resources"
)


class TestRunEventCodec:
    """Check emitted bytes against the five independently maintained vectors."""

    @pytest.mark.parametrize(
        argnames="variant",
        argvalues=(
            "run_started",
            "routing_committed",
            "task_requested",
            "task_committed",
            "run_settled",
        ),
    )
    def test__encode__exact_capacity__preserves_golden_bytes(
        self, *, repository_root: pathlib.Path, variant: str
    ) -> None:
        """Require the original bytes, including the newline, at the limit.

        Parameters
        ----------
        repository_root
            Active checkout owning the pre-codec vectors.
        variant
            One event label with a fixed canonical document. Construct the
            nominal record through the mapping API, not this codec's decoder.
        """
        expected: bytes = (
            repository_root / _RESOURCES / f"{variant}.json"
        ).read_bytes()
        event: events.RunEvent = events.RunEvent.from_mapping(
            values=mapping_json.TypedJsonMappingDeserializer().deserialize(
                wire=expected
            )
        )
        codec: _codec.RunEventCodec = _codec.RunEventCodec(
            maximum_event_bytes=len(expected)
        )
        assert codec.encode(event=event) == expected

    def test__encode__one_byte_over__rejects_without_truncation(
        self, *, repository_root: pathlib.Path
    ) -> None:
        """Never shorten a valid settlement to fit the storage capacity.

        Parameters
        ----------
        repository_root
            Active checkout with the fixed settlement document. Its last
            newline counts toward the independently measured byte limit.
        """
        wire: bytes = (
            repository_root / _RESOURCES / "run_settled.json"
        ).read_bytes()
        event: events.RunEvent = events.RunEvent.from_json(wire=wire)
        codec: _codec.RunEventCodec = _codec.RunEventCodec(
            maximum_event_bytes=len(wire) - 1
        )
        with pytest.raises(expected_exception=ValueError, match="byte bound"):
            codec.encode(event=event)

    def test__encode__binding_width__limits_cpn_string_sequences(
        self, *, repository_root: pathlib.Path
    ) -> None:
        """Enforce transport width even on an otherwise valid CPN binding.

        Parameters
        ----------
        repository_root
            Active checkout supplying a routing event with no assignments.

        Notes
        -----
        The CPN permits nonempty strings without this transport's array cap.
        Require exactly 65,536 emitted entries and reject one additional entry
        while still far below the event byte ceiling.
        """
        template: events.RunEvent = events.RunEvent.from_json(
            wire=(
                repository_root / _RESOURCES / "routing_committed.json"
            ).read_bytes()
        )
        assert type(template.payload) is events.RoutingCommitted
        codec: _codec.RunEventCodec = _codec.RunEventCodec()
        size: int
        for size in (65_536, 65_537):
            binding: state.BindingState = state.BindingState.from_mapping(
                values={
                    "transition": "move",
                    "assignments": (
                        {
                            "variable": "names",
                            "kind": "string_sequence",
                            "value": ("entry",) * size,
                        },
                    ),
                }
            )
            event: events.RunEvent = dataclasses.replace(
                template,
                payload=dataclasses.replace(
                    template.payload, selected_binding=binding
                ),
            )
            if size == 65_536:
                assert codec.encode(event=event).count(b'"entry"') == 65_536
            else:
                with pytest.raises(
                    expected_exception=ValueError, match="entry bound"
                ):
                    codec.encode(event=event)

    def test__encode__mapping__requires_nominal_event(self) -> None:
        """Reject a mapping before attempting to serialize an event record."""
        with pytest.raises(expected_exception=TypeError, match="RunEvent"):
            _codec.RunEventCodec().encode(event={})  # type: ignore[arg-type]

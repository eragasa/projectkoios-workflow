"""Software verification of RunEventCodec admission and malformed wire data.

Fixed vectors and synthetic mutations test one event at a time. No storage,
owner invocation, replay, performance guarantee or scientific claim is made.
"""

from __future__ import annotations

import json
import pathlib

import pytest
from projectkoios.workflow.execution.pure.durable import _codec, errors, events

_RESOURCES: pathlib.Path = pathlib.Path(
    "tests/projectkoios/workflow/execution/pure/durable/resources"
)


class TestRunEventCodec:
    """Verify canonical admission, incompatibility and pre-parse limits."""

    @pytest.mark.parametrize(
        argnames=("variant", "ordinal", "digest"),
        argvalues=[
            pytest.param(
                "run_started",
                0,
                "863f277fabea0e86f9fc5e600b7454e257f011b5f8e89dcaee1cde69c8766fba",
                id="start-with-marking",
            ),
            pytest.param(
                "routing_committed",
                1,
                "52c2a19c3aa491623dd5a3902e6f39b77e0a821ed2d0e033da8150e228aa165c",
                id="routing-binding",
            ),
            pytest.param(
                "task_requested",
                2,
                "44c2452edce2759db0c447efa8fc4cf383dd623c52bc01b31df68ad7839d0deb",
                id="pending-task",
            ),
            pytest.param(
                "task_committed",
                3,
                "fde2dbd58319e76575ba873d47ad42faabe6c500a1bb2f4edccf56d3c68abe6a",
                id="admitted-task",
            ),
            pytest.param(
                "run_settled",
                4,
                "4e42f8857cd796d8562ba3a28ea7db725a695b98164a6630581fe9e8d0fb0524",
                id="settlement",
            ),
        ],
    )
    def test__decode__golden_event__retains_kind_position_and_digest(
        self,
        *,
        repository_root: pathlib.Path,
        variant: str,
        ordinal: int,
        digest: str,
    ) -> None:
        """Require exact admission at the byte limit without using encode.

        Parameters
        ----------
        repository_root
            Active checkout containing the pre-codec JSON vectors.
        variant, ordinal, digest
            Independently pinned wire label, position and semantic SHA-256.
        """
        wire: bytes = (
            repository_root / _RESOURCES / f"{variant}.json"
        ).read_bytes()
        event: events.RunEvent = _codec.RunEventCodec(
            maximum_event_bytes=len(wire)
        ).decode(wire=wire)
        assert type(event) is events.RunEvent
        assert event.kind.value == variant
        assert event.event_ordinal == ordinal
        assert event.digest.value == digest

    @pytest.mark.parametrize(
        argnames=("original", "alternative"),
        argvalues=[
            pytest.param(b"}\n", b"}", id="missing-newline"),
            pytest.param(
                b'"completed"', rb'"\u0063ompleted"', id="alternate-escape"
            ),
            pytest.param(
                b'"event_ordinal": 4', b'"event_ordinal":4', id="spacing"
            ),
        ],
    )
    def test__decode__same_fields__rejects_alternate_bytes(
        self,
        *,
        repository_root: pathlib.Path,
        original: bytes,
        alternative: bytes,
    ) -> None:
        """Reject even semantically identical JSON with a valid event digest.

        Parameters
        ----------
        repository_root
            Active checkout supplying a canonical settlement.
        original, alternative
            One substitution preserving the standard JSON value. The original
            digest therefore cannot distinguish these byte spellings.
        """
        wire: bytes = (
            repository_root / _RESOURCES / "run_settled.json"
        ).read_bytes()
        changed: bytes = wire.replace(original, alternative, 1)
        assert changed != wire
        assert json.loads(s=changed) == json.loads(s=wire)
        with pytest.raises(
            expected_exception=ValueError, match="not canonical"
        ):
            _codec.RunEventCodec().decode(wire=changed)

    @pytest.mark.parametrize(
        argnames=("original", "replacement", "reason"),
        argvalues=[
            pytest.param(
                b'"event_ordinal": 4',
                b'"event_ordinal": 4, "event_ordinal": 4',
                "duplicate",
                id="duplicate-root",
            ),
            pytest.param(
                b'"failure_code": null',
                rb'"failure_code": null, "failure_\u0063ode": null',
                "duplicate",
                id="escaped-nested-duplicate",
            ),
            pytest.param(
                b'"event_ordinal": 4,', b"", "fields differ", id="missing-key"
            ),
            pytest.param(
                b'"failure_code":',
                b'"extra": 0, "failure_code":',
                "fields differ",
                id="unknown-payload-key",
            ),
            pytest.param(
                b'"event_ordinal": 4',
                b'"event_ordinal": true',
                "field type",
                id="boolean-counter",
            ),
            pytest.param(
                b'"run_settled"', b'"finished"', "EventKind", id="unknown-kind"
            ),
            pytest.param(
                b'"identity": "4e42',
                b'"identity": "5e42',
                "event digest",
                id="forged-digest",
            ),
        ],
    )
    def test__decode__invalid_record__rejects_at_owning_boundary(
        self,
        *,
        repository_root: pathlib.Path,
        original: bytes,
        replacement: bytes,
        reason: str,
    ) -> None:
        """Reject a single wire defect for its own reason, not stale bytes.

        Parameters
        ----------
        repository_root
            Active checkout containing an independently valid settlement.
        original, replacement
            Exact fragment and changed JSON syntax or field value.
        reason
            Expected validation category before canonical byte comparison.
        """
        wire: bytes = (
            repository_root / _RESOURCES / "run_settled.json"
        ).read_bytes()
        assert wire.count(original) == 1
        with pytest.raises(expected_exception=ValueError, match=reason):
            _codec.RunEventCodec().decode(
                wire=wire.replace(original, replacement)
            )

    @pytest.mark.parametrize(
        argnames=("original", "replacement"),
        argvalues=[
            pytest.param(
                b'"contract_version": 1',
                b'"contract_version": 2',
                id="event-version",
            ),
            pytest.param(
                b'"marking_profile_identity": "projectkoios',
                b'"marking_profile_identity": "future',
                id="marking-profile",
            ),
            pytest.param(
                b"projectkoios.workflow.cpn-execution-profile:1:6",
                b"projectkoios.workflow.cpn-execution-profile:1:7",
                id="execution-profile",
            ),
        ],
    )
    def test__decode__unsupported_profile__preserves_incompatibility(
        self,
        *,
        repository_root: pathlib.Path,
        original: bytes,
        replacement: bytes,
    ) -> None:
        """Keep unsupported contracts distinct from malformed event data.

        Parameters
        ----------
        repository_root
            Active checkout supplying a start event with both profiles.
        original, replacement
            Change only the first matching version or profile commitment.
        """
        wire: bytes = (
            repository_root / _RESOURCES / "run_started.json"
        ).read_bytes()
        assert original in wire
        with pytest.raises(expected_exception=errors.IncompatibleProfile):
            _codec.RunEventCodec().decode(
                wire=wire.replace(original, replacement, 1)
            )

    @pytest.mark.parametrize(
        argnames=("wire", "reason"),
        argvalues=[
            pytest.param(b"", "byte bound", id="empty"),
            pytest.param(b"\xef\xbb\xbf{}", "BOM", id="bom"),
            pytest.param(b'{"bad":"\xff"}', "utf-8", id="invalid-utf8"),
            pytest.param(b"{}{}", "Extra data", id="second-document"),
            pytest.param(b'{"key":}', "Expecting value", id="missing-value"),
            pytest.param(b'{"key":NaN}', "nonstandard", id="nonfinite"),
            pytest.param(b'{"key":1e9999}', "finite", id="overflow"),
            pytest.param(b"[]", "field type", id="foreign-root"),
            pytest.param(
                b'{"__projectkoios_type__":"foreign"}',
                "unknown typed JSON tag",
                id="unknown-tag",
            ),
        ],
    )
    def test__decode__invalid_document__rejects_wire(
        self, *, wire: bytes, reason: str
    ) -> None:
        """Reject invalid event documents rather than coercing their values.

        Parameters
        ----------
        wire
            Minimal bytes outside the single strict typed JSON object contract.
        reason
            Expected parser or transport diagnosis, not a later mismatch in
            the event's required fields.
        """
        with pytest.raises(expected_exception=ValueError, match=reason):
            _codec.RunEventCodec().decode(wire=wire)

    def test__decode__capacity__cannot_expand_the_hard_limit(self) -> None:
        """Pin the default 64 MiB ceiling and reject a larger reader budget.

        A deployment can lower this capacity, not disable it. These checks
        validate the declared policy without allocating a 64 MiB fixture.
        """
        assert _codec.RunEventCodec().maximum_event_bytes == 67_108_864
        with pytest.raises(expected_exception=ValueError, match="capacity"):
            _codec.RunEventCodec(maximum_event_bytes=67_108_865)
        with pytest.raises(expected_exception=ValueError, match="capacity"):
            _codec.RunEventCodec(maximum_event_bytes=0)
        with pytest.raises(expected_exception=TypeError, match="integer"):
            _codec.RunEventCodec(maximum_event_bytes=True)

    def test__decode__oversize__checks_bytes_before_parsing(self) -> None:
        """A byte over capacity must fail even before invalid UTF-8 is read."""
        codec: _codec.RunEventCodec = _codec.RunEventCodec(
            maximum_event_bytes=3
        )
        with pytest.raises(expected_exception=ValueError, match="byte bound"):
            codec.decode(wire=b"{}\n\xff")

    def test__decode__non_bytes__rejects_mutable_buffer(self) -> None:
        """Only immutable bytes can represent a stable transport document."""
        with pytest.raises(
            expected_exception=TypeError, match="built-in bytes"
        ):
            _codec.RunEventCodec().decode(wire=bytearray())  # type: ignore[arg-type]

    @pytest.mark.parametrize(
        argnames=("depth", "reason"),
        argvalues=[
            pytest.param(16, "fields differ", id="at-limit-reaches-schema"),
            pytest.param(17, "depth bound", id="one-over"),
            pytest.param(10_000, "depth bound", id="beyond-parser-stack"),
        ],
    )
    def test__decode__nesting__bounds_before_recursive_parse(
        self, *, depth: int, reason: str
    ) -> None:
        """Reject excessive nesting before recursion or field admission.

        Parameters
        ----------
        depth
            Container count including the root object. The extra field makes
            the at-limit case intentionally invalid only at schema admission.
        reason
            Expected structural or schema diagnosis for this depth.
        """
        wire: bytes = (
            b'{"extra":' + b"[" * (depth - 1) + b"]" * (depth - 1) + b"}"
        )
        with pytest.raises(expected_exception=ValueError, match=reason):
            _codec.RunEventCodec().decode(wire=wire)

    def test__decode__quoted_delimiters__do_not_spend_structure_budget(
        self,
    ) -> None:
        """Escaped quotes and backslashes must not expose string contents.

        The synthetic extra field must reach schema rejection, despite more
        than 16 brackets and 65,536 commas inside its JSON string.
        """
        text: str = '\\"' + "[" * 100 + "," * 65_537 + "\\"
        wire: bytes = json.dumps(obj={"extra": text}).encode(encoding="utf-8")
        with pytest.raises(
            expected_exception=ValueError, match="fields differ"
        ):
            _codec.RunEventCodec().decode(wire=wire)

    def test__decode__repeated_assignment__rejects_invalid_binding(
        self, *, repository_root: pathlib.Path
    ) -> None:
        """Reject duplicate names through the CPN binding owner.

        Parameters
        ----------
        repository_root
            Active checkout containing a routing event. Fill its empty typed
            tuple with two individually valid assignments of the same name.
            Binding validation must reject them before event digest checking.
        """
        wire: bytes = (
            repository_root / _RESOURCES / "routing_committed.json"
        ).read_bytes()
        assignment: bytes = b'{"variable":"x","kind":"integer","value":1}'
        assert wire.count(b'"items": []') == 1
        changed: bytes = wire.replace(
            b'"items": []',
            b'"items": [' + assignment + b"," + assignment + b"]",
        )
        with pytest.raises(
            expected_exception=ValueError, match="variable names"
        ):
            _codec.RunEventCodec().decode(wire=changed)

    def test__decode__duplicate_marking_key__rejects_inner_document(
        self, *, repository_root: pathlib.Path
    ) -> None:
        """Reject equal duplicate fields in the embedded marking JSON.

        Parameters
        ----------
        repository_root
            Checkout owning a valid start event. Only the embedded marking
            repeats its identifier; the enclosing object still has unique keys.
        """
        wire: bytes = (
            repository_root / _RESOURCES / "run_started.json"
        ).read_bytes()
        field: bytes = rb"\"identifier\": \"m\""
        assert wire.count(field) == 1
        changed: bytes = wire.replace(field, field + b", " + field)
        with pytest.raises(
            expected_exception=ValueError,
            match="marking representation is invalid",
        ):
            _codec.RunEventCodec().decode(wire=changed)

    def test__decode__embedded_marking__bounds_inner_document(
        self, *, repository_root: pathlib.Path
    ) -> None:
        """Detect deep marking JSON hidden inside a shallow envelope string.

        Parameters
        ----------
        repository_root
            Active checkout providing all required header fields. Replacing
            only the initial marking must trip the depth guard before the
            recursive marking decoder or a stale digest check.
        """
        wire: bytes = (
            repository_root / _RESOURCES / "run_started.json"
        ).read_bytes()
        start: bytes = b'"initial_marking_json": "'
        end: bytes = b'",\n    "initial_marking_sha256"'
        prefix: bytes = wire.split(start, 1)[0]
        suffix: bytes = wire.split(end, 1)[1]
        nested: bytes = b"[" * 10_000 + b"]" * 10_000
        with pytest.raises(expected_exception=ValueError, match="depth bound"):
            _codec.RunEventCodec().decode(
                wire=prefix + start + nested + end + suffix
            )

    def test__decode__dense_arrays__bound_total_parser_work(self) -> None:
        """Reject many individually legal arrays under the byte limit.

        Sixteen arrays of 65,536 zeros consume 1,048,576 entries before
        counting their enclosing list. A per-container cap alone would miss
        this case; the structural rejection must precede schema validation.
        """
        row: bytes = b"[" + b"0," * 65_535 + b"0]"
        wire: bytes = b'{"extra":[' + b",".join([row] * 16) + b"]}"
        with pytest.raises(
            expected_exception=ValueError, match="aggregate structure"
        ):
            _codec.RunEventCodec().decode(wire=wire)

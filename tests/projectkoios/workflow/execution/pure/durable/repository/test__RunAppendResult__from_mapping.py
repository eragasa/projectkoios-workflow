"""Software verification of RunAppendResult reconstruction.

Synthetic acknowledgements do not prove persistence, idempotency or replay.
"""

from __future__ import annotations

import pytest
from projectkoios.serialization import typed_values
from projectkoios.workflow.execution.pure.durable import events, repository


class TestRunAppendResult:
    """Check which exact append outcomes can carry an acknowledged event."""

    @pytest.mark.parametrize(
        argnames="label",
        argvalues=[
            pytest.param("appended", id="new-write"),
            pytest.param("idempotent", id="exact-repeat"),
        ],
    )
    def test__from_mapping__confirmed__requires_exact_event(
        self, *, label: str, run_prefix: tuple[events.RunEvent, ...]
    ) -> None:
        """Both positive observations require a complete event, not a key.

        Parameters
        ----------
        label
            Independent positive wire labels.
        run_prefix
            Verified fixture providing the original task commit. Compare the
            reconstructed nested event to the original, not the codec output.
        """
        expected: events.RunEvent = run_prefix[3]
        result: repository.RunAppendResult = (
            repository.RunAppendResult.from_mapping(
                values={"outcome": label, "event": expected.to_dict()}
            )
        )
        assert result.to_dict() == {"outcome": label, "event": expected}
        assert result.event == expected
        with pytest.raises(expected_exception=ValueError, match="confirmed"):
            repository.RunAppendResult.from_mapping(
                values={"outcome": label, "event": None}
            )

    @pytest.mark.parametrize(
        argnames="label",
        argvalues=[
            pytest.param("conflict", id="stale-head"),
            pytest.param("indeterminate", id="unknown-write-status"),
            pytest.param("error", id="storage-error"),
        ],
    )
    def test__from_mapping__unconfirmed__requires_explicit_null(
        self, *, label: str, run_prefix: tuple[events.RunEvent, ...]
    ) -> None:
        """Do not return a trusted event for a stale or uncertain write.

        Parameters
        ----------
        label
            Each unconfirmed outcome, with its literal canonical JSON form.
        run_prefix
            A valid proposal must not leak through the failure branch.
        """
        result: repository.RunAppendResult = (
            repository.RunAppendResult.from_mapping(
                values={"outcome": label, "event": None}
            )
        )
        assert result.event is None
        assert result.to_json() == (
            b'{\n  "event": null,\n  "outcome": "'
            + label.encode(encoding="ascii")
            + b'"\n}\n'
        )
        with pytest.raises(expected_exception=ValueError, match="confirmed"):
            repository.RunAppendResult.from_mapping(
                values={"outcome": label, "event": run_prefix[0]}
            )

    @pytest.mark.parametrize(
        argnames="label",
        argvalues=[
            pytest.param("conflict", id="stale-head"),
            pytest.param("indeterminate", id="unknown-write-status"),
            pytest.param("error", id="storage-error"),
        ],
    )
    def test__from_mapping__forbidden_event__rejects_before_reconstruction(
        self, *, label: str, run_prefix: tuple[events.RunEvent, ...]
    ) -> None:
        """Reject the outer partition before interpreting an inner version.

        Parameters
        ----------
        label
            An outcome that cannot acknowledge any event.
        run_prefix
            The start vector with a future version would raise a distinct
            incompatibility error if its reconstruction were attempted.
        """
        future: dict[str, typed_values.SerializableValue] = {
            **run_prefix[0].to_dict(),
            "contract_version": 2,
        }
        with pytest.raises(expected_exception=ValueError, match="confirmed"):
            repository.RunAppendResult.from_mapping(
                values={"outcome": label, "event": future}
            )

    @pytest.mark.parametrize(
        argnames=("values", "error"),
        argvalues=[
            pytest.param(
                {"outcome": "conflict"}, ValueError, id="missing-event"
            ),
            pytest.param(
                {"outcome": "error", "event": None, "code": "failed"},
                ValueError,
                id="extra-key",
            ),
            pytest.param(
                {"outcome": "corrupt", "event": None},
                ValueError,
                id="load-only",
            ),
            pytest.param(
                {"outcome": False, "event": None}, TypeError, id="boolean"
            ),
            pytest.param(
                {"outcome": "appended", "event": "0" * 64},
                TypeError,
                id="digest-only",
            ),
        ],
    )
    def test__from_mapping__invalid_shape__rejects_record(
        self,
        *,
        values: dict[str, typed_values.SerializableValue],
        error: type[Exception],
    ) -> None:
        """Require the exact append vocabulary and field inventory.

        Parameters
        ----------
        values, error
            Invalid typed mapping and required error category.
        """
        with pytest.raises(expected_exception=error):
            repository.RunAppendResult.from_mapping(values=values)

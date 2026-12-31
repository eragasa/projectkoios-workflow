"""Closed error reasons must never conceal a progress or result claim."""

from __future__ import annotations

import pytest
from projectkoios.workflow.execution.pure.durable import observations


class TestErrorObservation:
    """Use literal wire state, not serializer-generated expectations."""

    def test__from_mapping__corruption__rejects_progress_and_free_text(
        self,
    ) -> None:
        """Only the caller key and a bounded cause belong in an error."""
        values: dict[str, str] = {
            "outcome": "error",
            "run_identity": "test",
            "reason": "corrupt",
        }
        owner: type[observations.ErrorObservation] = (
            observations.ErrorObservation
        )
        error: observations.ErrorObservation = owner.from_mapping(values=values)
        assert error.to_json() == (
            b'{\n  "outcome": "error",\n  "reason": "corrupt",\n'
            b'  "run_identity": "test"\n}\n'
        )
        with pytest.raises(expected_exception=ValueError):
            owner.from_mapping(values={**values, "reason": "unbounded text"})
        with pytest.raises(expected_exception=ValueError, match="fields"):
            owner.from_mapping(values={**values, "result_kind": "failed"})
        with pytest.raises(expected_exception=ValueError, match="fields"):
            owner.from_mapping(values={**values, "head": None})

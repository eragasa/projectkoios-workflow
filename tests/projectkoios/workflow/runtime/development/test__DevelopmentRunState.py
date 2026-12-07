"""Verify canonical persistence for ``DevelopmentRunState`` records.

The class-owned tests cover standard Project Koios JSON reconstruction, closed
schema validation, and rejection of pickle persistence. They establish no
external Task authority or deployed persistence claim.
"""

from __future__ import annotations

import pickle

import pytest
from projectkoios.workflow.core.identities import WorkflowRunIdentity
from projectkoios.workflow.runtime.development.net import (
    DeterministicDevelopmentTaskNet,
)
from projectkoios.workflow.runtime.development.records import (
    DevelopmentRunState,
    MothershipTaskReference,
)


class TestDevelopmentRunState:
    """Own verification of the complete development-run state record."""

    @staticmethod
    def _state() -> DevelopmentRunState:
        """Return one exact revision-zero development state.

        Returns
        -------
        DevelopmentRunState
            A complete initial state using the canonical development marking.
        """
        run_identity = WorkflowRunIdentity("development-state-test")
        marking = DeterministicDevelopmentTaskNet().initial_marking(
            run_identity=run_identity
        )
        return DevelopmentRunState(
            task_reference=MothershipTaskReference(
                document_identity="projectkoios.tasks.test",
                document_version="1.0.0",
                task_identity="development-state-test",
                canonical_sha256="c" * 64,
            ),
            run_identity=run_identity,
            initial_marking=marking,
            current_marking=marking,
            requests=(),
            results=(),
            firings=(),
            revision=0,
        )

    def test__json__round_trips_standard_typed_state(self) -> None:
        """Round-trip the complete state through canonical typed JSON.

        Exact byte stability is required after reconstruction. This verifies
        local representation and validation only, not long-term schema support.
        """
        selected = self._state()

        payload = selected.to_json()
        reconstructed = DevelopmentRunState.from_json(payload)

        assert reconstructed == selected
        assert reconstructed.to_json() == payload
        assert b'"run_identity": "development-state-test"' in payload
        assert b'"revision": 0' in payload

    def test__json__rejects_unknown_state_field(self) -> None:
        """Reject a mapping outside the closed development-state schema."""
        values = dict(self._state().to_dict())
        values["unknown"] = "value"

        with pytest.raises(ValueError, match="closed schema"):
            DevelopmentRunState.from_dict(values)

    def test__pickle__is_rejected(self) -> None:
        """Reject pickle so canonical typed JSON remains the sole format."""
        with pytest.raises(TypeError, match="does not support pickle"):
            pickle.dumps(self._state())

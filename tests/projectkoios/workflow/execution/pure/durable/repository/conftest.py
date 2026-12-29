"""Offline inputs for software verification of the pure run repository.

The vectors are synthetic. The probe records calls and supplies scripted
responses; it implements neither storage nor CPN execution.
"""

from __future__ import annotations

import pathlib

import pytest
from projectkoios.workflow.execution.pure.durable import (
    digests,
    events,
    repository,
)
from projectkoios.workflow.sdk.workflow import identities


@pytest.fixture
def run_prefix(*, repository_root: pathlib.Path) -> tuple[events.RunEvent, ...]:
    """Read the five fixed records in their independently specified order.

    Parameters
    ----------
    repository_root
        Active checkout containing the original canonical event vectors.

    Returns
    -------
    tuple of RunEvent
        A start, routing commit, request, task commit and settlement. The
        admitted budget is two transitions, not five events.
    """
    resources: pathlib.Path = (
        repository_root
        / "tests/projectkoios/workflow/execution/pure/durable/resources"
    )
    return tuple(
        events.RunEvent.from_json(
            wire=(resources / f"{label}.json").read_bytes()
        )
        for label in (
            "run_started",
            "routing_committed",
            "task_requested",
            "task_committed",
            "run_settled",
        )
    )


class RepositoryProbe(repository.RunRepository):
    """Expose adapter calls without implementing a second run repository."""

    def __init__(self) -> None:
        """Begin with no calls and no default successful response."""
        self.loads: list[identities.WorkflowRunIdentity] = []
        self.proposals: list[
            tuple[events.RunEvent, digests.EventDigest | None]
        ] = []
        self.load_result: repository.RunLoadResult | None = None
        self.append_result: repository.RunAppendResult | None = None

    def _load(
        self, *, run_id: identities.WorkflowRunIdentity
    ) -> repository.RunLoadResult:
        """Record one read and return the scripted observation.

        Parameters
        ----------
        run_id
            Run forwarded by the public operation.

        Returns
        -------
        RunLoadResult
            Scripted result, or deliberate invalid null for a contract test.
        """
        self.loads.append(run_id)
        return self.load_result  # type: ignore[return-value]

    def _append(
        self,
        *,
        event: events.RunEvent,
        expected_predecessor_digest: digests.EventDigest | None,
    ) -> repository.RunAppendResult:
        """Record one compare-and-append and return the scripted observation.

        Parameters
        ----------
        event, expected_predecessor_digest
            Proposed successor and predecessor forwarded to the adapter.

        Returns
        -------
        RunAppendResult
            Scripted result, or deliberate invalid null for a contract test.
        """
        self.proposals.append((event, expected_predecessor_digest))
        return self.append_result  # type: ignore[return-value]


@pytest.fixture
def probe() -> RepositoryProbe:
    """Isolate each test's calls and responses.

    Returns
    -------
    RepositoryProbe
        Fresh nominal adapter with no connection to persistence.
    """
    return RepositoryProbe()

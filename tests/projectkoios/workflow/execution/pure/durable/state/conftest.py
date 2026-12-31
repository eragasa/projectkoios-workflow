"""Share immutable Task-event inputs without a database or runtime."""

from __future__ import annotations

import pathlib

import pytest
from projectkoios.workflow.execution.pure.durable import events


@pytest.fixture
def task_pair(
    *, repository_root: pathlib.Path
) -> tuple[events.RunEvent, events.RunEvent]:
    """Decode the independently fixed request and commit once per case.

    Parameters
    ----------
    repository_root
        Active checkout supplied by pytest configuration.

    Returns
    -------
    tuple of RunEvent and RunEvent
        A request following one route and its successful Task commit.
    """
    resources: pathlib.Path = (
        repository_root
        / "tests/projectkoios/workflow/execution/pure/durable/resources"
    )
    return (
        events.RunEvent.from_json(
            wire=(resources / "task_requested.json").read_bytes()
        ),
        events.RunEvent.from_json(
            wire=(resources / "task_committed.json").read_bytes()
        ),
    )

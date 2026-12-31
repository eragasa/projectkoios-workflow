"""Software verification of the nominal RunRepository load port.

The scripted adapter demonstrates correlation, not actual storage or replay.
"""

from __future__ import annotations

import abc
import inspect
from typing import TYPE_CHECKING

import pytest
from projectkoios.workflow.execution.pure.durable import events, repository
from projectkoios.workflow.sdk.workflow import identities

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure.durable.repository import (
        conftest,
    )


class TestRunRepository:
    """Check the runtime boundary independently of any concrete store."""

    def test__load__abstract_port__cannot_bypass_checked_operations(
        self,
    ) -> None:
        """Require a nominal ABC and reject shadowing either checked operation.

        An empty subtype cannot supply storage behavior. Constructing classes
        dynamically checks runtime enforcement independently of static final.
        """
        owner: abc.ABCMeta = repository.RunRepository
        assert inspect.isabstract(object=owner)
        assert inspect.isabstract(object=type("Incomplete", (owner,), {}))
        operation: str
        for operation in ("load", "append"):
            with pytest.raises(
                expected_exception=TypeError, match="overridden"
            ):
                type("Bypass", (owner,), {operation: None})

    def test__load__matching_run__returns_complete_prefix_once(
        self,
        *,
        probe: conftest.RepositoryProbe,
        run_prefix: tuple[events.RunEvent, ...],
    ) -> None:
        """Require one read for the caller key and the entire observed chain.

        Parameters
        ----------
        probe
            Scripted adapter recording forwarded run identifiers.
        run_prefix
            Fixed records for the literal caller key ``run``.
        """
        requested: identities.WorkflowRunIdentity = (
            identities.WorkflowRunIdentity(value="run")
        )
        probe.load_result = repository.RunLoadResult(
            outcome=repository.LoadOutcome.LOADED, events=run_prefix
        )
        result: repository.RunLoadResult = probe.load(run_id=requested)
        assert result.events == run_prefix
        assert result is not probe.load_result
        for checked, source in zip(result.events, run_prefix, strict=True):
            assert checked is not source
            assert checked.payload is not source.payload
        assert probe.loads == [requested]
        assert probe.proposals == []
        object.__setattr__(probe.loads[0], "value", "changed-after-load")
        assert requested.value == "run"
        assert result.events[0].run_id == requested

    def test__load__foreign_prefix__rejects_substitution(
        self,
        *,
        probe: conftest.RepositoryProbe,
        run_prefix: tuple[events.RunEvent, ...],
    ) -> None:
        """Reject an internally linked prefix for another caller.

        Parameters
        ----------
        probe
            Adapter returning an otherwise successful load.
        run_prefix
            The fixed stream is for ``run``, never ``other``.
        """
        probe.load_result = repository.RunLoadResult(
            outcome=repository.LoadOutcome.LOADED, events=run_prefix
        )
        with pytest.raises(expected_exception=ValueError, match="another run"):
            probe.load(run_id=identities.WorkflowRunIdentity(value="other"))

    def test__load__indeterminate__does_not_retry_or_assume_absence(
        self, *, probe: conftest.RepositoryProbe
    ) -> None:
        """Forward uncertainty without synthesizing a missing stream.

        Parameters
        ----------
        probe
            Single indeterminate response with observable call count.
        """
        probe.load_result = repository.RunLoadResult(
            outcome=repository.LoadOutcome.INDETERMINATE, events=()
        )
        requested: identities.WorkflowRunIdentity = (
            identities.WorkflowRunIdentity(value="run")
        )
        result: repository.RunLoadResult = probe.load(run_id=requested)
        assert result.outcome is repository.LoadOutcome.INDETERMINATE
        assert probe.loads == [requested]
        assert probe.proposals == []

    def test__load__foreign_types__rejects_before_and_after_delegation(
        self, *, probe: conftest.RepositoryProbe
    ) -> None:
        """Reject lexical lookalikes before reading and null adapter responses.

        Parameters
        ----------
        probe
            Initially unconfigured adapter; only the nominal key may reach it.
        """
        with pytest.raises(
            expected_exception=TypeError, match="WorkflowRunIdentity"
        ):
            probe.load(run_id="run")  # type: ignore[arg-type]
        assert not probe.loads
        with pytest.raises(expected_exception=TypeError, match="RunLoadResult"):
            probe.load(run_id=identities.WorkflowRunIdentity(value="run"))
        assert len(probe.loads) == 1

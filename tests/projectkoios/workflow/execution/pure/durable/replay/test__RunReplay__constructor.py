"""Verify the nominal repository boundary for durable replay."""

from __future__ import annotations

from unittest import mock

import pytest
from projectkoios.workflow.execution.pure.durable import replay, repository


class TestRunReplay:
    """A matching method inventory is not a repository contract."""

    def test__constructor__reported_class__requires_inherited_load(
        self,
    ) -> None:
        """A mock reporting the ABC as its class bypasses isinstance alone."""
        adapter: mock.Mock = mock.Mock(spec_set=repository.RunRepository)
        assert isinstance(adapter, repository.RunRepository)
        with pytest.raises(expected_exception=TypeError, match="RunRepository"):
            replay.RunReplay(repository=adapter)
        adapter.load.assert_not_called()

    def test__constructor__structural_adapter__rejects_before_io(self) -> None:
        """Pass a dynamic load/append lookalike without a nominal ABC."""
        adapter: mock.Mock = mock.Mock(spec_set=["load", "append"])
        with pytest.raises(expected_exception=TypeError, match="RunRepository"):
            replay.RunReplay(repository=adapter)
        assert not adapter.mock_calls

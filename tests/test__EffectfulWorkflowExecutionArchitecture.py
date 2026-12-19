from __future__ import annotations

from pathlib import Path

_REPOSITORY_ROOT = Path(__file__).parents[1]
_INTEGRATIONS_ROOT = _REPOSITORY_ROOT / "docs" / "tasks" / "integrations"
_IDENTITY_DESIGN = (
    _INTEGRATIONS_ROOT
    / "effectful_runtime_identity_and_history_architecture.md"
)
_EXECUTION_DESIGN = (
    _INTEGRATIONS_ROOT / "effectful_workflow_execution_architecture.md"
)
_INDEX = _INTEGRATIONS_ROOT / "index.md"


def test__effectful_architecture__is_indexed_with_existing_documents() -> None:
    index = _INDEX.read_text(encoding="utf-8")

    assert _IDENTITY_DESIGN.is_file()
    assert _EXECUTION_DESIGN.is_file()
    assert "effectful_runtime_identity_and_history_architecture.md" in index
    assert "effectful_workflow_execution_architecture.md" in index


def test__effectful_identity__uses_an_acyclic_attempt_preimage() -> None:
    design = _IDENTITY_DESIGN.read_text(encoding="utf-8")

    assert "The commitment excludes the attempt identity" in design
    assert "exact pre-intent request-commitment identity" in design
    assert "EFFECTFUL_OCCURRENCE_SELECTED" in design
    assert "advances only the attempt ordinal" in design


def test__effectful_history__closes_bounds_and_settlement() -> None:
    design = _IDENTITY_DESIGN.read_text(encoding="utf-8")

    assert "`maximum_transition_count` in `1..100000`" in design
    for result in (
        "`COMPLETED`",
        "`QUIESCENT`",
        "`DEADLOCKED`",
        "`TRANSITION_LIMIT_REACHED`",
    ):
        assert result in design
    assert "settlement is classified before limit exhaustion" in " ".join(
        design.split()
    )


def test__effectful_execution__preserves_owner_and_pure_boundaries() -> None:
    design = _EXECUTION_DESIGN.read_text(encoding="utf-8")

    assert "The CPN marking is the only scheduling state" in design
    assert "It does not receive a provisional\nattempt identity" in design
    assert "Replay is not `WorkflowPureReplay`" in design
    assert "owner host's stable start behavior" in design
    assert (
        "`SUCCEEDED`, `FAILED_AFTER_APPLY`, and `AMBIGUOUS` block automatic"
        in design
    )
    assert (
        "`REJECTED_BEFORE_EFFECT` and `KNOWN_NOT_APPLIED` do not block"
        in design
    )

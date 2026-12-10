"""Dependency direction from the Workflow service to its SDK boundary."""

from pathlib import Path


def test__service_does_not_consume_unadopted_child_run_candidate(
    workflow_service_source_root: Path,
) -> None:
    """Keep child-run DTOs outside Workflow service implementation."""
    for path in workflow_service_source_root.rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert "workflow.sdk.task_workflow.child_run" not in source
        assert "_child_run_serialization" not in source
        assert "_child_run_validation" not in source

from __future__ import annotations

import ast
from pathlib import Path

import projectkoios.workflow_sdk as sdk_root
from projectkoios.workflow_sdk import child_run

_REPOSITORY = Path(__file__).resolve().parents[4]
_SERVICE_SOURCE = _REPOSITORY / "src" / "python" / "projectkoios" / "workflow"
_SDK_SOURCE = (
    _REPOSITORY / "sdk" / "src" / "python" / "projectkoios" / "workflow_sdk"
)
_CANDIDATE_ROOT_NAMES = {
    "ChildRunAdmittedInput",
    "ChildRunCreateCommand",
    "ChildRunCreator",
    "ChildRunCreatorDeploymentBinding",
    "ChildRunObserveQuery",
    "ChildRunRegistryObserver",
    "WorkflowChildRunCreateCommandIdentity",
    "WorkflowChildRunObserveQueryIdentity",
}


def test_child_run_candidate_remains_direct_module_private() -> None:
    assert child_run.__all__ == ()
    assert all(not hasattr(sdk_root, name) for name in _CANDIDATE_ROOT_NAMES)


def test_workflow_service_does_not_import_or_consume_slice_4() -> None:
    for path in _SERVICE_SOURCE.rglob("*.py"):
        source = path.read_text()
        assert "workflow_sdk.child_run" not in source
        assert "_child_run_serialization" not in source
        assert "_child_run_validation" not in source


def test_child_run_codec_keeps_type_erasure_at_the_json_boundary() -> None:
    codec_sources = [
        (_SDK_SOURCE / name).read_text()
        for name in (
            "child_run.py",
            "_child_run_serialization.py",
            "_child_run_validation.py",
        )
    ]
    child_run_source = codec_sources[0]
    codec_body = child_run_source.split(
        "# Private full-record codec support.", 1
    )[1]
    assert "dict[str, object]" not in codec_body
    assert all(
        "dict[str, object]" not in source for source in codec_sources[1:]
    )
    assert "def _decode_by_type" not in child_run_source
    assert "class _AbstractIdentityEncoder" in child_run_source
    assert "class _AbstractIdentityDecoder" in child_run_source
    assert "class _IdentityDecoderFactory" in child_run_source


def test_candidate_has_no_io_dynamic_execution_or_owner_imports() -> None:
    allowed_standard_modules = {
        "__future__",
        "abc",
        "collections",
        "dataclasses",
        "hashlib",
        "inspect",
        "json",
        "types",
        "typing",
    }
    allowed_sdk_modules = {
        "_child_run_serialization",
        "_child_run_validation",
        "_task_contract_validation",
        "_validation",
        "child_run",
        "definitions",
        "identities",
        "payloads",
    }
    forbidden_calls = {"eval", "exec", "compile", "__import__"}
    forbidden_roots = {
        "importlib",
        "os",
        "pathlib",
        "pickle",
        "random",
        "requests",
        "socket",
        "subprocess",
        "time",
        "urllib",
    }
    for name in (
        "child_run.py",
        "_child_run_serialization.py",
        "_child_run_validation.py",
    ):
        tree = ast.parse((_SDK_SOURCE / name).read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id not in forbidden_calls
            if isinstance(node, ast.Import):
                roots = {alias.name.split(".", 1)[0] for alias in node.names}
                assert roots <= allowed_standard_modules
                assert roots.isdisjoint(forbidden_roots)
            if isinstance(node, ast.ImportFrom) and node.module is not None:
                root = node.module.split(".", 1)[0]
                allowed = (
                    allowed_standard_modules
                    if node.level == 0
                    else allowed_sdk_modules
                )
                assert root in allowed
                assert root not in forbidden_roots

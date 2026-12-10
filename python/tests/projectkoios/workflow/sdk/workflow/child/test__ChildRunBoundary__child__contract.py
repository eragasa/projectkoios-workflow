"""Software verification for the child Workflow SDK package boundary."""

from __future__ import annotations

import importlib
from pathlib import Path

import pytest

pytestmark = pytest.mark.software_verification


class TestChildRunBoundary:
    """Own package-boundary tests for child Workflow records."""

    def test_package__legacy_definition_module__is_not_importable(self) -> None:
        with pytest.raises(ModuleNotFoundError):
            importlib.import_module("projectkoios.workflow.sdk.task.definitions")

    def test_package__legacy_identity_preimage_module__is_absent(self) -> None:
        with pytest.raises(ModuleNotFoundError):
            importlib.import_module(
                "projectkoios.workflow.sdk.workflow.child._identity_preimages"
            )

    def test_package__initializer__contains_documentation_only(self) -> None:
        module = importlib.import_module("projectkoios.workflow.sdk.workflow.child")
        module_file = module.__file__
        assert module_file is not None
        source = Path(module_file).read_text(encoding="utf-8")

        assert "from ." not in source
        assert "import *" not in source

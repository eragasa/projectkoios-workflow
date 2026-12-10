from __future__ import annotations

import importlib
import json
from typing import cast

import pytest
from projectkoios.json_schema import (
    JSON_SCHEMA_CONSTRAINTS,
    JSON_SCHEMA_ITEM_CONSTRAINTS,
    DataObjectSchemaGenerationRequest,
    DataObjectSchemaGenerator,
)
from projectkoios.tasks.base import Task as MothershipTask


def test_json_schema_api_has_no_legacy_module_alias() -> None:
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("projectkoios.schema")


def test_generator_exposes_pinned_model_first_task_schema_contract() -> None:
    assert JSON_SCHEMA_CONSTRAINTS == "json_schema"
    assert JSON_SCHEMA_ITEM_CONSTRAINTS == "json_schema_items"

    request = DataObjectSchemaGenerationRequest(
        model_type=MothershipTask,
        schema_id=(
            "https://projectkoios.com/specs/json/workflow/"
            "sdk-task/schema/v1/schema.json"
        ),
        schema_version="1.0.0",
        title="Workflow SDK Mothership Task",
    )
    generator = DataObjectSchemaGenerator()
    first = generator.action(request=request)
    second = generator.action(request=request)
    schema = cast(dict[str, object], json.loads(first.schema_bytes))
    definitions = cast(dict[str, object], schema["$defs"])
    task_schema = cast(dict[str, object], definitions["Task"])
    properties = cast(dict[str, object], task_schema["properties"])
    task_id = cast(dict[str, object], properties["task_id"])
    non_goals = cast(dict[str, object], properties["non_goals"])

    assert first.schema_bytes == second.schema_bytes
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["$id"] == request.schema_id
    assert schema["x-projectkoios-contract-version"] == "1.0.0"
    assert schema["$ref"] == "#/$defs/Task"
    assert task_schema["additionalProperties"] is False
    assert task_id["minLength"] == 3
    assert task_id["maxLength"] == 80
    assert non_goals["minItems"] == 1
    assert non_goals["uniqueItems"] is True

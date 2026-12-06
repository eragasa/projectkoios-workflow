from __future__ import annotations

import ast
from pathlib import Path

import projectkoios.workflow_sdk as sdk_root
import projectkoios.workflow_sdk.child_run as child_run_package
from projectkoios.workflow_sdk.child_run import creation, observation, structure

_REPOSITORY = Path(__file__).resolve().parents[4]
_SERVICE_SOURCE = _REPOSITORY / "src" / "python" / "projectkoios" / "workflow"
_SDK_SOURCE = (
    _REPOSITORY / "sdk" / "src" / "python" / "projectkoios" / "workflow_sdk"
)
_CHILD_RUN_SOURCE = _SDK_SOURCE / "child_run"
_EXPECTED_SOURCE_PATHS = {
    "__init__.py",
    "_codec/__init__.py",
    "_codec/_decoding.py",
    "_codec/_encoding.py",
    "_codec/_records.py",
    "_codec/_types.py",
    "_identity_preimages.py",
    "_identity_values.py",
    "_json.py",
    "_port_sealing.py",
    "_validation.py",
    "creation.py",
    "observation.py",
    "structure.py",
}
_CANDIDATE_CLASS_HOMES = {
    "ChildRunAdmittedInput": structure,
    "ChildRunConflictObservation": structure,
    "ChildRunExportDeclaration": structure,
    "ChildRunRuntimeRelation": structure,
    "ChildRunCreateCommand": creation,
    "ChildRunCreateConflict": creation,
    "ChildRunCreated": creation,
    "ChildRunCreateError": creation,
    "ChildRunCreateExactExisting": creation,
    "ChildRunCreateIndeterminate": creation,
    "ChildRunCreateRejected": creation,
    "ChildRunCreateResult": creation,
    "ChildRunCreateResults": creation,
    "ChildRunCreator": creation,
    "ChildRunCreatorDeploymentBinding": creation,
    "ChildRunObservedAbsent": observation,
    "ChildRunObservedConflict": observation,
    "ChildRunObservedExactExisting": observation,
    "ChildRunObserveError": observation,
    "ChildRunObserveIndeterminate": observation,
    "ChildRunObserveQuery": observation,
    "ChildRunObserveResult": observation,
    "ChildRunObserveResults": observation,
    "ChildRunRegistryObserver": observation,
}
_CARRIED_MODULES = {
    "_candidate_no_pickle",
    "_task_contract_validation",
    "_validation",
    "definitions",
    "identities",
    "payloads",
}
_DERIVED_IDENTITY_TYPES = (
    "WorkflowChildCreatorDeploymentBindingIdentity",
    "WorkflowChildInputAdmissionIdentity",
    "WorkflowChildRunConflictObservationIdentity",
    "WorkflowChildRunCreateCommandIdentity",
    "WorkflowChildRunCreateResultIdentity",
    "WorkflowChildRunExportDeclarationIdentity",
    "WorkflowChildRunObserveQueryIdentity",
    "WorkflowChildRunObserveResultIdentity",
    "WorkflowChildRunRuntimeRelationIdentity",
)
_DX2_HOMES = {
    "ChildRunCreateOutcome": creation,
    "ChildRunCreateResults": creation,
    "narrow_child_run_create_result": creation,
    "ChildRunObserveOutcome": observation,
    "ChildRunObserveResults": observation,
    "narrow_child_run_observe_result": observation,
}
_EXPECTED_IMPORTS = {
    "child_run.__init__": (set(), set(), set()),
    "child_run.structure": (
        {"child_run._identity_values", "child_run._validation"},
        {"_candidate_no_pickle", "definitions", "identities", "payloads"},
        {"dataclasses"},
    ),
    "child_run.creation": (
        {
            "child_run._identity_values",
            "child_run._port_sealing",
            "child_run._validation",
            "child_run.structure",
        },
        {"_candidate_no_pickle", "definitions", "identities"},
        {"abc", "dataclasses", "typing"},
    ),
    "child_run.observation": (
        {
            "child_run._identity_values",
            "child_run._port_sealing",
            "child_run._validation",
            "child_run.structure",
        },
        {"_candidate_no_pickle", "identities"},
        {"abc", "dataclasses", "typing"},
    ),
    "child_run._json": (
        set(),
        {"serialization.mapping_json", "serialization.typed_values"},
        {"collections", "typing"},
    ),
    "child_run._validation": (
        set(),
        {"_task_contract_validation", "_validation"},
        {"collections"},
    ),
    "child_run._identity_preimages": (
        {"child_run._json", "child_run._validation"},
        {"identities"},
        {"hashlib"},
    ),
    "child_run._identity_values": (
        {"child_run._identity_preimages", "child_run._json"},
        {"definitions", "identities", "payloads"},
        set(),
    ),
    "child_run._port_sealing": (
        set(),
        set(),
        {"abc", "inspect", "types", "typing"},
    ),
    "child_run._codec.__init__": (set(), set(), set()),
    "child_run._codec._types": (
        {"child_run._json"},
        set(),
        {"typing"},
    ),
    "child_run._codec._records": (
        {"child_run.creation", "child_run.observation", "child_run.structure"},
        set(),
        {"typing"},
    ),
    "child_run._codec._encoding": (
        {
            "child_run._codec._records",
            "child_run._codec._types",
            "child_run._identity_values",
            "child_run._json",
            "child_run.creation",
            "child_run.observation",
            "child_run.structure",
        },
        set(),
        {"abc", "typing"},
    ),
    "child_run._codec._decoding": (
        {
            "child_run._codec._records",
            "child_run._codec._types",
            "child_run._identity_preimages",
            "child_run._json",
            "child_run._validation",
            "child_run.creation",
            "child_run.observation",
            "child_run.structure",
        },
        {"definitions", "identities", "payloads"},
        {"abc", "dataclasses", "typing"},
    ),
}


def _module_name(path: Path) -> str:
    relative = path.relative_to(_SDK_SOURCE).with_suffix("")
    parts = relative.parts
    if parts[-1] == "__init__":
        return ".".join(parts[:-1]) + ".__init__"
    return ".".join(parts)


def _resolved_import(
    module_name: str,
    node: ast.ImportFrom,
    imported_name: str | None = None,
) -> str:
    if node.level == 0:
        assert node.module is not None
        return node.module
    package_parts = module_name.split(".")[:-1]
    base = package_parts[: len(package_parts) - node.level + 1]
    suffix = node.module if node.module is not None else imported_name
    assert suffix is not None
    return ".".join((*base, *suffix.split(".")))


def _classified_imports(
    path: Path,
) -> tuple[set[str], set[str], set[str]]:
    module_name = _module_name(path)
    tree = ast.parse(path.read_text())
    top_level = {
        id(node)
        for node in tree.body
        if isinstance(node, (ast.Import, ast.ImportFrom))
    }
    all_imports = [
        node
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
    ]
    assert all(id(node) in top_level for node in all_imports)
    assert not any(
        isinstance(node, ast.Name) and node.id == "TYPE_CHECKING"
        for node in ast.walk(tree)
    )

    internal: set[str] = set()
    carried: set[str] = set()
    standard: set[str] = set()
    for node in all_imports:
        if isinstance(node, ast.Import):
            imported_modules = [alias.name for alias in node.names]
        elif node.module is None:
            imported_modules = [
                _resolved_import(module_name, node, alias.name)
                for alias in node.names
            ]
        else:
            imported_modules = [_resolved_import(module_name, node)]
        for imported in imported_modules:
            if imported == "__future__":
                continue
            if imported.startswith("child_run."):
                internal.add(imported)
            elif imported in _CARRIED_MODULES:
                carried.add(imported)
            elif imported.startswith("projectkoios.workflow_sdk."):
                carried.add(imported.removeprefix("projectkoios.workflow_sdk."))
            elif imported.startswith("projectkoios.serialization."):
                carried.add(imported.removeprefix("projectkoios."))
            elif "." not in imported or imported.split(".", 1)[0] in {
                "abc",
                "collections",
                "dataclasses",
                "hashlib",
                "inspect",
                "json",
                "types",
                "typing",
            }:
                standard.add(imported.split(".", 1)[0])
            else:
                raise AssertionError(f"unexpected import in {path}: {imported}")
    return internal, carried, standard


def _union_attribute_names(node: ast.expr) -> tuple[str, ...]:
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return _union_attribute_names(node.left) + _union_attribute_names(
            node.right
        )
    assert isinstance(node, ast.Attribute)
    return (node.attr,)


def _union_names(node: ast.expr) -> tuple[str, ...]:
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return _union_names(node.left) + _union_names(node.right)
    assert isinstance(node, ast.Name)
    return (node.id,)


def _annotation_text(node: ast.expr | None) -> str | None:
    return None if node is None else ast.unparse(node)


def _assert_ast_signature(
    function: ast.FunctionDef,
    *,
    positional: tuple[tuple[str, str | None], ...],
    keyword_only: tuple[tuple[str, str], ...],
    returns: str,
) -> None:
    assert function.args.posonlyargs == []
    assert function.args.vararg is None
    assert function.args.kwarg is None
    assert function.args.defaults == []
    assert (
        tuple(
            (argument.arg, _annotation_text(argument.annotation))
            for argument in function.args.args
        )
        == positional
    )
    assert (
        tuple(
            (argument.arg, _annotation_text(argument.annotation))
            for argument in function.args.kwonlyargs
        )
        == keyword_only
    )
    assert all(default is None for default in function.args.kw_defaults)
    assert _annotation_text(function.returns) == returns


def test_child_run_candidate_remains_direct_module_private() -> None:
    assert child_run_package.__all__ == ()
    assert sdk_root.__all__ == [
        "WORKFLOW_SDK_CONTRACT_ID",
        "WORKFLOW_SDK_VERSION",
    ]
    for name, module in _CANDIDATE_CLASS_HOMES.items():
        value = vars(module)[name]
        assert value.__module__ == module.__name__
        assert not hasattr(child_run_package, name)
        assert not hasattr(sdk_root, name)
    for module in (structure, creation, observation):
        assert module.__all__ == ()
    for name, assigned_module in _DX2_HOMES.items():
        assert hasattr(assigned_module, name)
        assert not any(
            hasattr(module, name)
            for module in (
                sdk_root,
                child_run_package,
                structure,
                creation if assigned_module is observation else observation,
            )
        )
    assert not hasattr(child_run_package, "DerivedIdentityValidator")
    assert not hasattr(sdk_root, "DerivedIdentityValidator")


def test_workflow_service_does_not_import_or_consume_slice_4() -> None:
    for path in _SERVICE_SOURCE.rglob("*.py"):
        source = path.read_text()
        assert "workflow_sdk.child_run" not in source
        assert "_child_run_serialization" not in source
        assert "_child_run_validation" not in source


def test_child_run_codec_keeps_type_erasure_at_the_json_boundary() -> None:
    actual_paths = {
        path.relative_to(_CHILD_RUN_SOURCE).as_posix()
        for path in _CHILD_RUN_SOURCE.rglob("*.py")
    }
    assert actual_paths == _EXPECTED_SOURCE_PATHS
    assert not (_SDK_SOURCE / "child_run.py").exists()
    assert not (_SDK_SOURCE / "_child_run_serialization.py").exists()
    assert not (_SDK_SOURCE / "_child_run_validation.py").exists()

    for relative_path in sorted(_EXPECTED_SOURCE_PATHS):
        path = _CHILD_RUN_SOURCE / relative_path
        module_name = _module_name(path)
        assert _classified_imports(path) == _EXPECTED_IMPORTS[module_name]
        assert (
            path.read_text().rstrip().endswith("__all__: tuple[str, ...] = ()")
        )

    sources = {
        relative_path: (_CHILD_RUN_SOURCE / relative_path).read_text()
        for relative_path in _EXPECTED_SOURCE_PATHS
    }
    codec_body = sources["_codec/_encoding.py"] + sources["_codec/_decoding.py"]
    assert "dict[str, object]" not in codec_body
    assert "def _decode_by_type" not in codec_body
    assert "class _AbstractIdentityEncoder" in sources["_codec/_encoding.py"]
    assert "class _AbstractIdentityDecoder" in sources["_codec/_decoding.py"]
    assert "class _IdentityDecoderFactory" in sources["_codec/_decoding.py"]

    preimages_tree = ast.parse(sources["_identity_preimages.py"])
    derived_aliases = [
        node
        for node in preimages_tree.body
        if isinstance(node, ast.TypeAlias)
        and isinstance(node.name, ast.Name)
        and node.name.id == "_DerivedChildRunIdentity"
    ]
    assert len(derived_aliases) == 1
    assert _union_attribute_names(derived_aliases[0].value) == (
        _DERIVED_IDENTITY_TYPES
    )
    validators = [
        node
        for node in preimages_tree.body
        if isinstance(node, ast.ClassDef)
        and node.name == "DerivedIdentityValidator"
    ]
    assert len(validators) == 1
    validator = validators[0]
    assert validator.bases == []
    assert validator.decorator_list == []
    slot_assignments = [
        node
        for node in validator.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name) and target.id == "__slots__"
            for target in node.targets
        )
    ]
    assert len(slot_assignments) == 1
    assert isinstance(slot_assignments[0].value, ast.Tuple)
    assert slot_assignments[0].value.elts == []
    validate_methods = [
        node
        for node in validator.body
        if isinstance(node, ast.FunctionDef) and node.name == "validate"
    ]
    assert len(validate_methods) == 1
    validate = validate_methods[0]
    assert [argument.arg for argument in validate.args.args] == ["self"]
    assert [argument.arg for argument in validate.args.kwonlyargs] == [
        "encoded_identity",
        "derived_identity",
    ]
    assert all(default is None for default in validate.args.kw_defaults)
    assert [
        ast.dump(argument.annotation, include_attributes=False)
        for argument in validate.args.kwonlyargs
    ] == [
        "Name(id='str', ctx=Load())",
        "Name(id='_DerivedChildRunIdentity', ctx=Load())",
    ]
    assert ast.dump(validate.returns, include_attributes=False) == (
        "Constant(value=None)"
    )
    assert len(validate.body) == 1
    assert ast.dump(validate.body[0], include_attributes=False) == (
        "If(test=Compare(left=Attribute(value=Name(id='derived_identity', "
        "ctx=Load()), attr='value', ctx=Load()), ops=[NotEq()], "
        "comparators=[Name(id='encoded_identity', ctx=Load())]), "
        "body=[Raise(exc=Call(func=Name(id='ValueError', ctx=Load()), "
        "args=[Constant(value='encoded identity differs from derived record "
        "identity')]))])"
    )

    decoding_tree = ast.parse(sources["_codec/_decoding.py"])
    validator_calls = [
        node
        for node in ast.walk(decoding_tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "validate"
        and isinstance(node.func.value, ast.Call)
        and isinstance(node.func.value.func, ast.Name)
        and node.func.value.func.id == "DerivedIdentityValidator"
    ]
    assert len(validator_calls) == 1
    assert ast.dump(validator_calls[0], include_attributes=False) == (
        "Call(func=Attribute(value=Call(func=Name("
        "id='DerivedIdentityValidator', ctx=Load())), attr='validate', "
        "ctx=Load()), "
        "keywords=[keyword(arg='encoded_identity', value=Name(id='identity', "
        "ctx=Load())), keyword(arg='derived_identity', "
        "value=Attribute(value=Name(id='value', ctx=Load()), "
        "attr='identity', ctx=Load()))])"
    )

    creation_tree = ast.parse(sources["creation.py"])
    observation_tree = ast.parse(sources["observation.py"])
    aliases = {
        node.name.id: node
        for tree in (creation_tree, observation_tree)
        for node in tree.body
        if isinstance(node, ast.TypeAlias) and isinstance(node.name, ast.Name)
    }
    assert _union_names(aliases["ChildRunCreateOutcome"].value) == (
        "ChildRunCreated",
        "ChildRunCreateExactExisting",
        "ChildRunCreateConflict",
        "ChildRunCreateRejected",
        "ChildRunCreateIndeterminate",
        "ChildRunCreateError",
    )
    assert _union_names(aliases["ChildRunObserveOutcome"].value) == (
        "ChildRunObservedExactExisting",
        "ChildRunObservedAbsent",
        "ChildRunObservedConflict",
        "ChildRunObserveIndeterminate",
        "ChildRunObserveError",
    )
    for private_name, public_name in (
        ("_CreateResultValue", "ChildRunCreateOutcome"),
        ("_ObserveResultValue", "ChildRunObserveOutcome"),
    ):
        private_value = aliases[private_name].value
        assert isinstance(private_value, ast.Name)
        assert private_value.id == public_name

    functions = {
        node.name: node
        for tree in (creation_tree, observation_tree)
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
    }
    bridge_specs = {
        "narrow_child_run_create_result": (
            "ChildRunCreateResult",
            "ChildRunCreateOutcome",
            "_CREATE_RESULT_TYPES",
            "unsupported child-run create result type",
        ),
        "narrow_child_run_observe_result": (
            "ChildRunObserveResult",
            "ChildRunObserveOutcome",
            "_OBSERVE_RESULT_TYPES",
            "unsupported child-run observe result type",
        ),
    }
    for function_name, (
        input_type,
        output_type,
        result_tuple,
        error_message,
    ) in bridge_specs.items():
        function = functions[function_name]
        _assert_ast_signature(
            function,
            positional=(),
            keyword_only=(("result", input_type),),
            returns=output_type,
        )
        body = function.body[1:]
        assert len(body) == 2
        guard, returned = body
        assert isinstance(guard, ast.If)
        assert ast.unparse(guard.test) == f"type(result) not in {result_tuple}"
        assert guard.orelse == []
        assert len(guard.body) == 1
        raised = guard.body[0]
        assert isinstance(raised, ast.Raise)
        assert isinstance(raised.exc, ast.Call)
        assert isinstance(raised.exc.func, ast.Name)
        assert raised.exc.func.id == "TypeError"
        assert len(raised.exc.args) == 1
        assert isinstance(raised.exc.args[0], ast.Constant)
        assert raised.exc.args[0].value == error_message
        assert raised.exc.keywords == []
        assert isinstance(returned, ast.Return)
        assert returned.value is not None
        assert ast.unparse(returned.value) == f"cast({output_type}, result)"

    helper_signatures = {
        "ChildRunCreateResults": {
            "__post_init__": ((), "None"),
            "created": (
                (
                    ("actual_child_run_identity", "WorkflowRunIdentity"),
                    (
                        "actual_child_net_instance_identity",
                        "WorkflowNetInstanceIdentity",
                    ),
                    (
                        "observation_reference_identity",
                        "WorkflowRetainedObservationReferenceIdentity",
                    ),
                ),
                "ChildRunCreated",
            ),
            "exact_existing": (
                (
                    ("actual_child_run_identity", "WorkflowRunIdentity"),
                    (
                        "actual_child_net_instance_identity",
                        "WorkflowNetInstanceIdentity",
                    ),
                    (
                        "observation_reference_identity",
                        "WorkflowRetainedObservationReferenceIdentity",
                    ),
                ),
                "ChildRunCreateExactExisting",
            ),
            "conflict": (
                (
                    (
                        "conflicts",
                        "tuple[ChildRunConflictObservation, ...]",
                    ),
                    (
                        "observation_reference_identity",
                        "WorkflowRetainedObservationReferenceIdentity",
                    ),
                ),
                "ChildRunCreateConflict",
            ),
            "rejected": (
                (
                    ("reason_codes", "tuple[str, ...]"),
                    (
                        "observation_reference_identity",
                        "WorkflowRetainedObservationReferenceIdentity",
                    ),
                ),
                "ChildRunCreateRejected",
            ),
            "indeterminate": (
                (
                    (
                        "observation_reference_identity",
                        "WorkflowRetainedObservationReferenceIdentity",
                    ),
                ),
                "ChildRunCreateIndeterminate",
            ),
            "error": (
                (("failure_codes", "tuple[str, ...]"),),
                "ChildRunCreateError",
            ),
            "error_with_observation": (
                (
                    ("failure_codes", "tuple[str, ...]"),
                    (
                        "observation_reference_identity",
                        "WorkflowRetainedObservationReferenceIdentity",
                    ),
                ),
                "ChildRunCreateError",
            ),
        },
        "ChildRunObserveResults": {
            "__post_init__": ((), "None"),
            "exact_existing": (
                (
                    ("relation", "ChildRunRuntimeRelation"),
                    (
                        "observed_registry_snapshot_identity",
                        "WorkflowChildRegistrySnapshotIdentity",
                    ),
                    (
                        "observation_reference_identity",
                        "WorkflowRetainedObservationReferenceIdentity",
                    ),
                ),
                "ChildRunObservedExactExisting",
            ),
            "absent": (
                (
                    (
                        "observed_registry_snapshot_identity",
                        "WorkflowChildRegistrySnapshotIdentity",
                    ),
                    (
                        "observation_reference_identity",
                        "WorkflowRetainedObservationReferenceIdentity",
                    ),
                ),
                "ChildRunObservedAbsent",
            ),
            "conflict": (
                (
                    (
                        "conflicts",
                        "tuple[ChildRunConflictObservation, ...]",
                    ),
                    (
                        "observed_registry_snapshot_identity",
                        "WorkflowChildRegistrySnapshotIdentity",
                    ),
                    (
                        "observation_reference_identity",
                        "WorkflowRetainedObservationReferenceIdentity",
                    ),
                ),
                "ChildRunObservedConflict",
            ),
            "indeterminate": (
                (
                    (
                        "observed_registry_snapshot_identity",
                        "WorkflowChildRegistrySnapshotIdentity",
                    ),
                    (
                        "observation_reference_identity",
                        "WorkflowRetainedObservationReferenceIdentity",
                    ),
                ),
                "ChildRunObserveIndeterminate",
            ),
            "error": (
                (("failure_codes", "tuple[str, ...]"),),
                "ChildRunObserveError",
            ),
            "error_with_observation": (
                (
                    ("failure_codes", "tuple[str, ...]"),
                    (
                        "observed_registry_snapshot_identity",
                        "WorkflowChildRegistrySnapshotIdentity",
                    ),
                    (
                        "observation_reference_identity",
                        "WorkflowRetainedObservationReferenceIdentity",
                    ),
                ),
                "ChildRunObserveError",
            ),
        },
    }
    helper_fields = {
        "ChildRunCreateResults": ("command", "ChildRunCreateCommand"),
        "ChildRunObserveResults": ("query", "ChildRunObserveQuery"),
    }
    helper_allowed_calls = {
        "ChildRunCreateResults": {
            "ChildRunCreateConflict",
            "ChildRunCreateError",
            "ChildRunCreateExactExisting",
            "ChildRunCreateIndeterminate",
            "ChildRunCreateRejected",
            "ChildRunCreated",
            "ValueError",
            "_conflicts_demonstrable",
            "_create_runtime_relation",
            "_validate_conflicts",
            "require_exact_type",
            "validate_codes",
        },
        "ChildRunObserveResults": {
            "ChildRunObserveError",
            "ChildRunObserveIndeterminate",
            "ChildRunObservedAbsent",
            "ChildRunObservedConflict",
            "ChildRunObservedExactExisting",
            "ValueError",
            "_conflicts_demonstrable",
            "_validate_conflicts",
            "_validate_observed_snapshot",
            "_validate_relation_against_query",
            "require_exact_type",
            "validate_codes",
        },
    }
    seen_helpers: set[str] = set()
    for tree in (creation_tree, observation_tree):
        for node in tree.body:
            if not (
                isinstance(node, ast.ClassDef)
                and node.name in helper_signatures
            ):
                continue
            seen_helpers.add(node.name)
            assert [ast.unparse(base) for base in node.bases] == [
                "CandidateNoPickle"
            ]
            assert len(node.decorator_list) == 1
            decorator = node.decorator_list[0]
            assert isinstance(decorator, ast.Call)
            assert isinstance(decorator.func, ast.Name)
            assert decorator.func.id == "dataclass"
            assert {
                keyword.arg: ast.literal_eval(keyword.value)
                for keyword in decorator.keywords
            } == {"frozen": True, "slots": True, "kw_only": True}
            fields_in_class = [
                item for item in node.body if isinstance(item, ast.AnnAssign)
            ]
            assert len(fields_in_class) == 1
            helper_field = fields_in_class[0]
            assert isinstance(helper_field.target, ast.Name)
            assert (
                helper_field.target.id,
                _annotation_text(helper_field.annotation),
            ) == helper_fields[node.name]
            assert helper_field.value is None
            methods = {
                item.name: item
                for item in node.body
                if isinstance(item, ast.FunctionDef)
            }
            assert set(methods) == set(helper_signatures[node.name])
            for method_name, (keyword_only, returns) in helper_signatures[
                node.name
            ].items():
                _assert_ast_signature(
                    methods[method_name],
                    positional=(("self", None),),
                    keyword_only=keyword_only,
                    returns=returns,
                )
            calls = [
                call
                for method in methods.values()
                for call in ast.walk(method)
                if isinstance(call, ast.Call)
            ]
            assert all(isinstance(call.func, ast.Name) for call in calls)
            assert {
                call.func.id
                for call in calls
                if isinstance(call.func, ast.Name)
            } <= helper_allowed_calls[node.name]
    assert seen_helpers == set(helper_signatures)

    private_sources = {
        relative_path: source
        for relative_path, source in sources.items()
        if any(part.startswith("_") for part in Path(relative_path).parts)
    }
    for source in private_sources.values():
        for candidate_name in _DX2_HOMES:
            assert candidate_name not in source

    assert sources["creation.py"].count("_CREATE_RESULT_TYPES =") == 1
    assert sources["observation.py"].count("_OBSERVE_RESULT_TYPES =") == 1
    for relative_path, source in sources.items():
        if relative_path != "creation.py":
            assert "_CREATE_RESULT_TYPES =" not in source
        if relative_path != "observation.py":
            assert "_OBSERVE_RESULT_TYPES =" not in source


def test_candidate_has_no_io_dynamic_execution_or_owner_imports() -> None:
    forbidden_calls = {
        "__import__",
        "compile",
        "eval",
        "exec",
        "getattr",
        "globals",
        "locals",
        "open",
        "vars",
    }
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
    for relative_path in _EXPECTED_SOURCE_PATHS:
        tree = ast.parse((_CHILD_RUN_SOURCE / relative_path).read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id not in forbidden_calls
            if isinstance(node, ast.Import):
                roots = {alias.name.split(".", 1)[0] for alias in node.names}
                assert roots.isdisjoint(forbidden_roots)
            if isinstance(node, ast.ImportFrom) and node.module is not None:
                assert node.module.split(".", 1)[0] not in forbidden_roots

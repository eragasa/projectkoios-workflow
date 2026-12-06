"""Private runtime sealing for nominal child Workflow run owner ports."""

from __future__ import annotations

import inspect
from abc import ABCMeta
from types import FunctionType, MappingProxyType
from typing import Final

_CHILD_PORT_SEALED: Final = "_child_port_sealed"


def _validate_hook_shape(value: object, name: str, keyword: str) -> None:
    if type(value) is not FunctionType:
        raise TypeError(f"{name} must be an ordinary instance method")
    parameters = tuple(inspect.signature(value).parameters.values())
    if (
        len(parameters) != 2
        or parameters[0].name != "self"
        or parameters[0].kind is not inspect.Parameter.POSITIONAL_OR_KEYWORD
        or parameters[0].default is not inspect.Parameter.empty
        or parameters[1].name != keyword
        or parameters[1].kind is not inspect.Parameter.KEYWORD_ONLY
        or parameters[1].default is not inspect.Parameter.empty
    ):
        raise TypeError(f"{name} has an invalid method signature")


def _validate_binding_property_shape(value: object) -> None:
    if type(value) is not property:
        raise TypeError("deployment_binding must be an exact property")
    if value.fget is None or value.fset is not None or value.fdel is not None:
        raise TypeError("deployment_binding must be a read-only property")
    if type(value.fget) is not FunctionType:
        raise TypeError("deployment_binding getter must be an ordinary function")
    parameters = tuple(inspect.signature(value.fget).parameters.values())
    if (
        len(parameters) != 1
        or parameters[0].name != "self"
        or parameters[0].kind is not inspect.Parameter.POSITIONAL_OR_KEYWORD
        or parameters[0].default is not inspect.Parameter.empty
    ):
        raise TypeError("deployment_binding getter has an invalid signature")


class _ChildPortMeta(ABCMeta):
    """Admit one exact implementation namespace, then seal the class."""

    def __new__(
        mcls,
        name: str,
        bases: tuple[type[object], ...],
        namespace: dict[str, object],
        **kwargs: object,
    ) -> _ChildPortMeta:
        if any(bool(base.__dict__.get("_child_port_final", False)) for base in bases):
            raise TypeError("concrete child-run port classes are final")
        direct_bases = [
            base for base in bases if bool(base.__dict__.get("_child_port_base", False))
        ]
        if direct_bases:
            if len(direct_bases) != 1 or len(bases) != 1:
                raise TypeError("child-run ports require one direct nominal base")
            base = direct_bases[0]
            template = base.__dict__["_child_port_template"]
            required = base.__dict__["_child_port_required"]
            assert type(template) is str
            assert type(required) is tuple
            if template in namespace:
                raise TypeError("child-run port template method is final")
            allowed_names = {
                "__annotations__",
                "__doc__",
                "__firstlineno__",
                "__module__",
                "__qualname__",
                "__slots__",
                "__static_attributes__",
                *required,
            }
            if set(namespace) - allowed_names or not set(required) <= set(namespace):
                raise TypeError("concrete child-run port namespace differs")
            annotations = namespace.get("__annotations__", {})
            if type(annotations) is not dict or annotations:
                raise TypeError("concrete child-run port annotations must be empty")
            if namespace.get("__slots__") != ():
                raise TypeError("concrete child-run ports require __slots__ = ()")
        cls = super().__new__(mcls, name, bases, namespace, **kwargs)
        if direct_bases:
            if inspect.isabstract(cls):
                raise TypeError("concrete child-run port retains abstract members")
            required_names = direct_bases[0].__dict__["_child_port_required"]
            assert type(required_names) is tuple
            for member in required_names:
                raw = cls.__dict__[member]
                if member == "deployment_binding":
                    _validate_binding_property_shape(raw)
                else:
                    parameter = "command" if member == "_create" else "query"
                    _validate_hook_shape(raw, member, parameter)
            type.__setattr__(cls, "_child_port_final", True)
        annotations = dict(cls.__dict__.get("__annotations__", {}))
        type.__setattr__(cls, "__annotations__", MappingProxyType(annotations))
        type.__setattr__(cls, _CHILD_PORT_SEALED, True)
        return cls

    def __setattr__(cls, name: str, value: object) -> None:
        if bool(cls.__dict__.get(_CHILD_PORT_SEALED, False)):
            raise TypeError("child-run port classes are sealed")
        super().__setattr__(name, value)

    def __delattr__(cls, name: str) -> None:
        if bool(cls.__dict__.get(_CHILD_PORT_SEALED, False)):
            raise TypeError("child-run port classes are sealed")
        super().__delattr__(name)


__all__: tuple[str, ...] = ()

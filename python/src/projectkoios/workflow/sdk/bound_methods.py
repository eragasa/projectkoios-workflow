"""Check captured synchronous instance methods without invoking them."""

from __future__ import annotations

import annotationlib
import inspect
import types

__all__ = ["SynchronousMethodValidator"]


class SynchronousMethodValidator:
    """Verify a single keyword call on an already selected Python receiver.

    The caller owns nominal admission, method selection and dispatch. Validation
    does not look up another method, inspect argument values or check results.
    """

    __slots__ = ()

    def validate(
        self, *, receiver: object, method: object, keyword_names: tuple[str, ...]
    ) -> None:
        """Check that the captured method accepts the intended synchronous call.

        Parameters
        ----------
        receiver
            Exact instance selected by the caller.
        method
            Untrusted call target captured from the instance.
        keyword_names
            Names supplied together at dispatch, excluding the receiver.

        Raises
        ------
        TypeError, ValueError
            The method is not verifiable, is bound to another instance, defers
            execution or cannot accept the intended call.
        """
        if (
            type(method) is not types.MethodType
            or method.__self__ is not receiver
            or type(method.__func__) is not types.FunctionType
            or hasattr(method.__func__, "__signature__")
            or hasattr(method.__func__, "__text_signature__")
            or inspect.iscoroutinefunction(obj=method)
            or inspect.isgeneratorfunction(obj=method)
            or inspect.isasyncgenfunction(obj=method)
        ):
            raise TypeError("expected a synchronous method bound to the receiver")

        # Include the receiver in binding so a keyword cannot fill its slot twice.
        # Placeholders suffice: signature binding never needs owner data.
        arguments: dict[str, None] = dict.fromkeys(keyword_names)
        if len(arguments) != len(keyword_names):
            raise TypeError("duplicate keyword in intended call")
        inspect.signature(
            obj=method.__func__,
            follow_wrapped=False,
            annotation_format=annotationlib.Format.STRING,
        ).bind(receiver, **arguments)

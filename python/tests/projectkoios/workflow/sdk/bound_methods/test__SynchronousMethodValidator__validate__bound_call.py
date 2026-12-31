"""Verify call compatibility without dispatching any captured method."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from unittest import mock

import pytest

from projectkoios.workflow.sdk import bound_methods


class _Adapter:
    """Supply real Python method signatures, never a working implementation."""

    def lookup(self, *, run_id: str, pending_request: bytes) -> None:
        """Trap dispatch of a synchronous two-keyword lookup.

        Parameters
        ----------
        run_id, pending_request
            Both names are required; their values are immaterial to binding.

        Raises
        ------
        AssertionError
            Validation entered the method body.
        """
        raise AssertionError("unexpected lookup")

    def accept(self, **keywords: object) -> None:
        """Trap dispatch of a method with an open keyword set.

        Parameters
        ----------
        **keywords
            Any keyword except the already supplied receiver is admissible.

        Raises
        ------
        AssertionError
            Validation entered the method body.
        """
        raise AssertionError("unexpected dispatch")

    async def deferred(self) -> None:
        """Declare a coroutine with no required arguments beyond the receiver."""

    def stream(self) -> Iterator[int]:
        """Provide a generator whose call shape alone would be valid.

        Yields
        ------
        int
            A synthetic value if the generator were consumed.
        """
        yield 1

    async def async_stream(self) -> AsyncIterator[int]:
        """Provide an asynchronous generator with an otherwise valid shape.

        Yields
        ------
        int
            A synthetic value if the generator were consumed.
        """
        yield 1


class TestSynchronousMethodValidator:
    """Distinguish synchronous instance calls from lookalikes before entry."""

    def test__validate__complete_call__does_not_dispatch(self) -> None:
        """Accept both required names in either order without calling lookup."""
        adapter: _Adapter = _Adapter()
        bound_methods.SynchronousMethodValidator().validate(
            receiver=adapter,
            method=adapter.lookup,
            keyword_names=("pending_request", "run_id"),
        )

    @pytest.mark.parametrize(
        argnames="names",
        argvalues=[
            pytest.param(("run_id",), id="missing-required-keyword"),
            pytest.param(
                ("run_id", "pending_request", "run_id"), id="duplicate-keyword"
            ),
            pytest.param(("run_id", "pending_request", "extra"), id="unknown-keyword"),
        ],
    )
    def test__validate__incompatible_arguments__rejects(
        self, *, names: tuple[str, ...]
    ) -> None:
        """Reject a call that cannot bind to the actual method.

        Parameters
        ----------
        names
            An invalid set of names for the two required lookup arguments.
        """
        adapter: _Adapter = _Adapter()
        with pytest.raises(expected_exception=TypeError):
            bound_methods.SynchronousMethodValidator().validate(
                receiver=adapter, method=adapter.lookup, keyword_names=names
            )

    def test__validate__receiver_collision__rejects(self) -> None:
        """Include the receiver even when all other keywords are accepted."""
        adapter: _Adapter = _Adapter()
        validator: bound_methods.SynchronousMethodValidator = (
            bound_methods.SynchronousMethodValidator()
        )
        validator.validate(
            receiver=adapter, method=adapter.accept, keyword_names=("request",)
        )
        with pytest.raises(expected_exception=TypeError):
            validator.validate(
                receiver=adapter, method=adapter.accept, keyword_names=("self",)
            )

    def test__validate__foreign_receiver__rejects(self) -> None:
        """Matching types and signatures do not establish the selected receiver."""
        with pytest.raises(expected_exception=TypeError):
            bound_methods.SynchronousMethodValidator().validate(
                receiver=_Adapter(),
                method=_Adapter().lookup,
                keyword_names=("run_id", "pending_request"),
            )

    @pytest.mark.parametrize(
        argnames="attribute",
        argvalues=[
            pytest.param("__signature__", id="signature-override"),
            pytest.param("__text_signature__", id="text-signature-override"),
        ],
    )
    def test__validate__advertised_signature__rejects(self, *, attribute: str) -> None:
        """Reject overrides even when inspection would otherwise ignore None.

        Parameters
        ----------
        attribute
            Signature metadata supplied by the implementation, not Python.
        """
        adapter: _Adapter = _Adapter()
        with (
            mock.patch.object(
                target=_Adapter.lookup, attribute=attribute, new=None, create=True
            ),
            pytest.raises(expected_exception=TypeError),
        ):
            bound_methods.SynchronousMethodValidator().validate(
                receiver=adapter,
                method=adapter.lookup,
                keyword_names=("run_id", "pending_request"),
            )

    @pytest.mark.parametrize(
        argnames="operation",
        argvalues=[
            pytest.param(None, id="noncallable"),
            pytest.param(len, id="builtin-function"),
            pytest.param(_Adapter.lookup, id="unbound-function"),
            pytest.param(_Adapter().deferred, id="coroutine"),
            pytest.param(_Adapter().stream, id="generator"),
            pytest.param(_Adapter().async_stream, id="async-generator"),
        ],
    )
    def test__validate__not_synchronous_instance_method__rejects(
        self, *, operation: object
    ) -> None:
        """Check method kind independently of call shape and receiver mismatch.

        Parameters
        ----------
        operation
            A missing or non-method implementation, or a deferred method bound
            to its actual receiver and requiring no further arguments.
        """
        receiver: object = getattr(operation, "__self__", None)
        with pytest.raises(expected_exception=TypeError):
            bound_methods.SynchronousMethodValidator().validate(
                receiver=receiver, method=operation, keyword_names=()
            )

"""Verify nominal store admission through the four generic repositories."""

from __future__ import annotations

import inspect
import pathlib
import traceback
from collections.abc import Callable
from unittest import mock

import pytest
from projectkoios.workflow import persistence
from projectkoios.workflow.persistence import sqlite, store
from projectkoios.workflow.runtime import repository
from projectkoios.workflow.sdk import bound_methods


class _StructuralStore:
    """Trap any attempt to test storage compatibility by performing I/O."""

    def read(
        self, request: store.RevisionReadRequest
    ) -> store.RevisionReadResult:
        """Reject a trial read.

        Parameters
        ----------
        request
            Observation that construction must not issue.

        Raises
        ------
        pytest.fail.Exception
            A trial read must fail the test even if admission catches Exception.
        """
        pytest.fail(reason="admission attempted a read")

    def commit(
        self, commit: store.RevisionCommit
    ) -> store.RevisionCommitResult:
        """Reject a trial append.

        Parameters
        ----------
        commit
            Candidate that construction must not submit.

        Raises
        ------
        pytest.fail.Exception
            A trial commit must fail even if admission catches Exception.
        """
        pytest.fail(reason="admission attempted a commit")


class _DeclaredStore(_StructuralStore, store.AtomicRevisionStore):
    """Inherit real methods while explicitly declaring the storage contract."""

    async def deferred(self, *, request: store.RevisionReadRequest) -> None:
        """Expose the right read keyword on an asynchronous implementation.

        Parameters
        ----------
        request
            A read that cannot return a synchronous result.
        """


@pytest.fixture(
    params=[
        pytest.param(
            repository.WorkflowRuntimeRepository, id="runtime-history"
        ),
        pytest.param(
            persistence.ExperimentalAtomicRevisionChildRunIntentRepository,
            id="child-intent",
        ),
        pytest.param(
            persistence.ExperimentalAtomicRevisionChildRunCreationRepository,
            id="child-creation",
        ),
        pytest.param(
            persistence.ExperimentalAtomicRevisionChildRunCoordinationRepository,
            id="child-coordination",
        ),
    ]
)
def consumer(*, request: pytest.FixtureRequest) -> Callable[..., object]:
    """Select a real repository constructor, not a substitute validator.

    Parameters
    ----------
    request
        Pytest parameter selecting one owner of a store dependency.

    Returns
    -------
    Callable
        Constructors share the store keyword but have different codec options.
    """
    constructor: Callable[..., object] = request.param
    return constructor


@pytest.fixture(
    params=[
        pytest.param("read", id="read-lookup"),
        pytest.param("commit", id="commit-lookup"),
        pytest.param("validate", id="sdk-validation"),
    ]
)
def admission_hook(
    *, request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> mock.Mock:
    """Isolate a failing attribute lookup or SDK check before dispatch.

    Parameters
    ----------
    request
        Admission stage to interrupt.
    monkeypatch
        Restore the concrete test store or SDK method after each case.

    Returns
    -------
    mock.Mock
        The selected dependency, whose side effect is set by the test.
    """
    stage: str = request.param
    hook: mock.Mock
    if stage == "validate":
        hook = mock.Mock()
        monkeypatch.setattr(
            target=bound_methods.SynchronousMethodValidator,
            name=stage,
            value=hook,
        )
    else:
        hook = mock.PropertyMock()
        monkeypatch.setattr(target=_DeclaredStore, name=stage, value=hook)
    return hook


class TestAtomicRevisionStore:
    """Require real inheritance and usable methods before storage access."""

    def test__bind_operations__requires_both_abstract_operations(self) -> None:
        """Keep the SQLite receipt lookup out of the two-operation contract."""
        assert persistence.AtomicRevisionStore is store.AtomicRevisionStore
        assert inspect.isabstract(object=store.AtomicRevisionStore)
        assert store.AtomicRevisionStore.__abstractmethods__ == {
            "read",
            "commit",
        }
        assert (
            store.AtomicRevisionStore
            in sqlite.SQLiteAtomicRevisionStore.__mro__
        )

    def test__bind_operations__accepts_concrete_store_without_io(
        self, *, consumer: Callable[..., object], tmp_path: pathlib.Path
    ) -> None:
        """Accept concrete and inherited implementations without a trial call.

        Parameters
        ----------
        consumer
            Repository receiving the store.
        tmp_path
            An unused root for a real SQLite configuration.
        """
        path: pathlib.Path = tmp_path / "private" / "history.sqlite3"
        consumer(store=sqlite.SQLiteAtomicRevisionStore(database_path=path))
        consumer(store=_DeclaredStore())
        assert not path.parent.exists()

    @pytest.mark.parametrize(
        argnames="kind",
        argvalues=[
            pytest.param("structural", id="same-methods"),
            pytest.param("virtual", id="registered-only"),
            pytest.param("reported", id="reported-class-only"),
        ],
    )
    def test__bind_operations__rejects_non_nominal_store(
        self, *, consumer: Callable[..., object], kind: str
    ) -> None:
        """Do not authorize a store by attribute presence or isinstance alone.

        Parameters
        ----------
        consumer, kind
            Repository and independent substitute for real inheritance.
        """
        candidate: object
        if kind == "virtual":

            class VirtualStore(_StructuralStore):
                """Register only this local subtype, not the shared fixture."""

            store.AtomicRevisionStore.register(VirtualStore)
            candidate = VirtualStore()
        elif kind == "reported":
            candidate = mock.Mock(spec_set=store.AtomicRevisionStore)
        else:
            candidate = _StructuralStore()
        assert store.AtomicRevisionStore not in type(candidate).__mro__
        if kind != "structural":
            assert isinstance(candidate, store.AtomicRevisionStore)
        with pytest.raises(
            expected_exception=TypeError, match="AtomicRevisionStore"
        ):
            consumer(store=candidate)

    def test__bind_operations__rejects_reported_bases(
        self, *, consumer: Callable[..., object]
    ) -> None:
        """Require actual inheritance even when the metaclass claims it.

        Parameters
        ----------
        consumer
            Repository receiving a structural implementation whose metaclass
            reports the storage contract in its method resolution order.
        """

        class ClaimedBases(type):
            """Report a base that the structural store never inherited."""

            @property
            def __mro__(cls) -> tuple[type, ...]:
                """Advertise the store contract during attribute lookup."""
                return (cls, store.AtomicRevisionStore, object)

        class Lookalike(_StructuralStore, metaclass=ClaimedBases):
            """Supply both methods without inheriting the contract."""

        assert store.AtomicRevisionStore in Lookalike.__mro__
        assert not issubclass(Lookalike, store.AtomicRevisionStore)
        with pytest.raises(
            expected_exception=TypeError, match="AtomicRevisionStore"
        ):
            consumer(store=Lookalike())

    @pytest.mark.parametrize(
        argnames=("member", "fault"),
        argvalues=[
            pytest.param("read", "missing", id="noncallable-read"),
            pytest.param("commit", "missing", id="noncallable-commit"),
            pytest.param("read", "foreign", id="another-stores-read"),
            pytest.param("commit", "foreign", id="another-stores-commit"),
            pytest.param("read", "swapped", id="read-requires-commit"),
            pytest.param("commit", "swapped", id="commit-requires-request"),
            pytest.param("read", "async", id="coroutine-read"),
        ],
    )
    def test__bind_operations__rejects_unusable_nominal_store(
        self, *, consumer: Callable[..., object], member: str, fault: str
    ) -> None:
        """Validate each actual target without calling either operation.

        Parameters
        ----------
        consumer, member, fault
            Constructor and single substituted operation on an isolated store.
        """
        candidate: _DeclaredStore = _DeclaredStore()
        replacement: object = None
        if fault == "foreign":
            other: _DeclaredStore = _DeclaredStore()
            replacement = other.read if member == "read" else other.commit
        elif fault == "swapped":
            replacement = (
                candidate.commit if member == "read" else candidate.read
            )
        elif fault == "async":
            replacement = candidate.deferred
        with (
            mock.patch.object(
                target=candidate, attribute=member, new=replacement
            ),
            pytest.raises(
                expected_exception=TypeError, match="AtomicRevisionStore"
            ),
        ):
            consumer(store=candidate)

    def test__bind_operations__noncallable_override_is_not_implementation(
        self, *, consumer: Callable[..., object]
    ) -> None:
        """Reject a concrete class whose abstract slot was filled with None.

        Parameters
        ----------
        consumer
            Constructor that must verify the actual methods even though the
            Python ABC machinery permits construction of this faulty store.
        """
        broken: type[store.AtomicRevisionStore] = type(
            "BrokenStore",
            (store.AtomicRevisionStore,),
            {"read": _StructuralStore.read, "commit": None},
        )
        candidate: store.AtomicRevisionStore = broken()
        with pytest.raises(
            expected_exception=TypeError, match="AtomicRevisionStore"
        ):
            consumer(store=candidate)

    def test__bind_operations__keeps_private_failures_out_of_diagnostics(
        self, *, consumer: Callable[..., object], admission_hook: mock.Mock
    ) -> None:
        """Expose only the bounded admission error, not the backend failure.

        Parameters
        ----------
        consumer
            Repository constructing its storage boundary.
        admission_hook
            Failed lookup or validation carrying synthetic private evidence.
        """
        failure: OSError = OSError("/synthetic/operator/path", b"private-body")
        failure.add_note("private-adapter-note")
        admission_hook.side_effect = failure
        with pytest.raises(expected_exception=TypeError) as raised:
            consumer(store=_DeclaredStore())

        admission_hook.assert_called_once()
        error: TypeError = raised.value
        assert error.args == ("unusable AtomicRevisionStore operations",)
        diagnostic: str = "".join(traceback.format_exception(error))
        assert "/synthetic/operator/path" not in diagnostic
        assert "private-body" not in diagnostic
        assert "private-adapter-note" not in diagnostic
        assert error.__cause__ is None
        assert error.__context__ is None
        assert not getattr(error, "__notes__", ())

    @pytest.mark.parametrize(
        argnames="control",
        argvalues=[
            pytest.param(KeyboardInterrupt, id="keyboard-interrupt"),
            pytest.param(SystemExit, id="system-exit"),
            pytest.param(GeneratorExit, id="generator-exit"),
        ],
    )
    def test__bind_operations__interruption_propagates(
        self,
        *,
        consumer: Callable[..., object],
        admission_hook: mock.Mock,
        control: type[BaseException],
    ) -> None:
        """Do not translate a process interruption into an admission failure.

        Parameters
        ----------
        consumer
            Repository constructing its storage boundary.
        admission_hook
            Lookup or validation interrupted before dispatch.
        control
            Process-control exception that must escape unchanged.
        """
        interruption: BaseException = control()
        admission_hook.side_effect = interruption
        with pytest.raises(expected_exception=control) as raised:
            consumer(store=_DeclaredStore())
        admission_hook.assert_called_once()
        assert raised.value is interruption

    def test__bind_operations__retains_the_checked_targets(self) -> None:
        """Later shadowing cannot replace the already admitted call targets."""
        candidate: _DeclaredStore = _DeclaredStore()
        read: Callable[
            [store.RevisionReadRequest], store.RevisionReadResult
        ] = candidate.read
        commit: Callable[[store.RevisionCommit], store.RevisionCommitResult] = (
            candidate.commit
        )
        operations: store.BoundRevisionOperations = (
            store.AtomicRevisionStore.bind_operations(self=candidate)
        )
        with (
            mock.patch.object(target=candidate, attribute="read", new=None),
            mock.patch.object(target=candidate, attribute="commit", new=None),
        ):
            assert operations.read == read
            assert operations.commit == commit

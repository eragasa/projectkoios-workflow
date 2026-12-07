"""Immutable records for one deterministic development Task run."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import NoReturn, Self, SupportsIndex

from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.marking.state import CpnMarkingState
from projectkoios.petrinet.cpn.markings import CpnMarking
from projectkoios.petrinet.cpn.place.identifier import CpnPlaceIdentifier
from projectkoios.petrinet.cpn.transition.identifier import (
    CpnTransitionIdentifier,
)
from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue
from projectkoios.workflow.core.identities import (
    WorkflowRunIdentity,
    WorkflowTransitionOutcomeIdentity,
    WorkflowTransitionRequestIdentity,
    stable_identity,
)

_MAX_TEXT_CHARACTERS = 4_096
_HEX = frozenset("0123456789abcdef")
_REQUEST_DOMAIN = "projectkoios.workflow.development-effect-request:1"
_RESULT_DOMAIN = "projectkoios.workflow.development-effect-result:1"


class _DevelopmentRecordNoPickle:
    """Reject noncanonical persistence for development records."""

    __slots__ = ()

    def __reduce__(self) -> NoReturn:
        """Reject pickle in favor of standard typed JSON."""
        raise TypeError(
            f"{type(self).__name__} does not support pickle; use to_json()"
        )

    def __reduce_ex__(self, protocol: SupportsIndex) -> NoReturn:
        """Reject protocol-specific pickle in favor of typed JSON."""
        del protocol
        self.__reduce__()


class DevelopmentEffectKind(StrEnum):
    """Closed external-effect roles in the first development slice."""

    IMPLEMENTATION = "implementation"
    TECHNICAL_REVIEW = "technical_review"


class DevelopmentEffectOutcome(StrEnum):
    """Closed deterministic outcomes admitted by the first slice."""

    COMPLETED = "completed"
    CHANGES_REQUIRED = "changes_required"
    NO_BLOCKING_FINDINGS = "no_blocking_findings"


_FIRING_ROUTE = tuple(
    CpnTransitionIdentifier(value)
    for value in (
        "dispatch_implementation",
        "admit_implementation",
        "dispatch_review",
        "admit_review_changes_required",
        "dispatch_implementation",
        "admit_implementation",
        "dispatch_review",
        "admit_review_no_blocking_findings",
    )
)
_REQUEST_ROUTE = (
    (DevelopmentEffectKind.IMPLEMENTATION, 1, _FIRING_ROUTE[0]),
    (DevelopmentEffectKind.TECHNICAL_REVIEW, 1, _FIRING_ROUTE[2]),
    (DevelopmentEffectKind.IMPLEMENTATION, 2, _FIRING_ROUTE[4]),
    (DevelopmentEffectKind.TECHNICAL_REVIEW, 2, _FIRING_ROUTE[6]),
)
_RESULT_ROUTE = (
    DevelopmentEffectOutcome.COMPLETED,
    DevelopmentEffectOutcome.CHANGES_REQUIRED,
    DevelopmentEffectOutcome.COMPLETED,
    DevelopmentEffectOutcome.NO_BLOCKING_FINDINGS,
)
_SUCCESSOR_MARKING_ROUTE = (
    ("implementation_waiting", 1),
    ("review_ready", 1),
    ("review_waiting", 1),
    ("implementation_ready", 2),
    ("implementation_waiting", 2),
    ("review_ready", 2),
    ("review_waiting", 2),
    ("human_decision_required", 2),
)
_ROUTE_BOUNDARIES = frozenset(
    {
        (0, 0, 0),
        (1, 1, 0),
        (1, 1, 1),
        (2, 1, 1),
        (3, 2, 1),
        (3, 2, 2),
        (4, 2, 2),
        (5, 3, 2),
        (5, 3, 3),
        (6, 3, 3),
        (7, 4, 3),
        (7, 4, 4),
        (8, 4, 4),
    }
)


@dataclass(frozen=True, slots=True)
class MothershipTaskReference(_DevelopmentRecordNoPickle, BaseTypedRecord):
    """Immutable reference to one reviewed Mothership Task definition."""

    document_identity: str
    document_version: str
    task_identity: str
    canonical_sha256: str

    def __post_init__(self) -> None:
        """Validate the bounded task reference and exact content digest."""
        for field_name in (
            "document_identity",
            "document_version",
            "task_identity",
        ):
            _DevelopmentStateReader.text(
                value=getattr(self, field_name),
                label=field_name,
            )
        _DevelopmentStateReader.digest(
            value=self.canonical_sha256,
            label="canonical_sha256",
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return current-vocabulary task-reference state."""
        return {
            "document_identity": self.document_identity,
            "document_version": self.document_version,
            "task_identity": self.task_identity,
            "canonical_sha256": self.canonical_sha256,
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one exact immutable task reference."""
        _DevelopmentStateReader.fields(
            values=values,
            expected={
                "document_identity",
                "document_version",
                "task_identity",
                "canonical_sha256",
            },
            label="task reference",
        )
        return cls(
            document_identity=_DevelopmentStateReader.text(
                value=values["document_identity"],
                label="document_identity",
            ),
            document_version=_DevelopmentStateReader.text(
                value=values["document_version"],
                label="document_version",
            ),
            task_identity=_DevelopmentStateReader.text(
                value=values["task_identity"],
                label="task_identity",
            ),
            canonical_sha256=_DevelopmentStateReader.text(
                value=values["canonical_sha256"],
                label="canonical_sha256",
            ),
        )


@dataclass(frozen=True, slots=True)
class DevelopmentEffectRequest(_DevelopmentRecordNoPickle, BaseTypedRecord):
    """One durable request created by a committed dispatch firing."""

    run_identity: WorkflowRunIdentity
    kind: DevelopmentEffectKind
    attempt: int
    dispatch_transition_identifier: CpnTransitionIdentifier

    def __post_init__(self) -> None:
        """Validate exact request correlation fields."""
        if type(self.run_identity) is not WorkflowRunIdentity:
            raise TypeError("run_identity must be WorkflowRunIdentity")
        if type(self.kind) is not DevelopmentEffectKind:
            raise TypeError("kind must be DevelopmentEffectKind")
        if type(self.attempt) is not int or self.attempt not in {1, 2}:
            raise ValueError("attempt must be one or two")
        if (
            type(self.dispatch_transition_identifier)
            is not CpnTransitionIdentifier
        ):
            raise TypeError(
                "dispatch_transition_identifier must be CpnTransitionIdentifier"
            )

    @property
    def identity(self) -> WorkflowTransitionRequestIdentity:
        """Return the deterministic request identity."""
        return WorkflowTransitionRequestIdentity(
            stable_identity(
                _REQUEST_DOMAIN,
                self.run_identity.value,
                self.kind.value,
                str(self.attempt),
                self.dispatch_transition_identifier.value,
            )
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return represented request state."""
        return {
            "run_identity": self.run_identity.value,
            "kind": self.kind.value,
            "attempt": self.attempt,
            "dispatch_transition_identifier": (
                self.dispatch_transition_identifier.value
            ),
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one exact effect request."""
        _DevelopmentStateReader.fields(
            values=values,
            expected={
                "run_identity",
                "kind",
                "attempt",
                "dispatch_transition_identifier",
            },
            label="effect request",
        )
        return cls(
            run_identity=WorkflowRunIdentity(
                _DevelopmentStateReader.text(
                    value=values["run_identity"],
                    label="run_identity",
                )
            ),
            kind=DevelopmentEffectKind(
                _DevelopmentStateReader.text(
                    value=values["kind"],
                    label="effect kind",
                )
            ),
            attempt=_DevelopmentStateReader.integer(
                value=values["attempt"],
                label="attempt",
            ),
            dispatch_transition_identifier=CpnTransitionIdentifier(
                _DevelopmentStateReader.text(
                    value=values["dispatch_transition_identifier"],
                    label="dispatch_transition_identifier",
                )
            ),
        )


@dataclass(frozen=True, slots=True)
class DevelopmentEffectResult(_DevelopmentRecordNoPickle, BaseTypedRecord):
    """One idempotently retained result for an exact effect request."""

    request_identity: WorkflowTransitionRequestIdentity
    outcome: DevelopmentEffectOutcome

    def __post_init__(self) -> None:
        """Validate exact retained-result correlation."""
        if type(self.request_identity) is not WorkflowTransitionRequestIdentity:
            raise TypeError(
                "request_identity must be WorkflowTransitionRequestIdentity"
            )
        if type(self.outcome) is not DevelopmentEffectOutcome:
            raise TypeError("outcome must be DevelopmentEffectOutcome")

    @property
    def identity(self) -> WorkflowTransitionOutcomeIdentity:
        """Return the deterministic result identity."""
        return WorkflowTransitionOutcomeIdentity(
            stable_identity(
                _RESULT_DOMAIN,
                self.request_identity.value,
                self.outcome.value,
            )
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return represented effect-result state."""
        return {
            "request_identity": self.request_identity.value,
            "outcome": self.outcome.value,
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one exact retained effect result."""
        _DevelopmentStateReader.fields(
            values=values,
            expected={"request_identity", "outcome"},
            label="effect result",
        )
        return cls(
            request_identity=WorkflowTransitionRequestIdentity(
                _DevelopmentStateReader.text(
                    value=values["request_identity"],
                    label="request_identity",
                )
            ),
            outcome=DevelopmentEffectOutcome(
                _DevelopmentStateReader.text(
                    value=values["outcome"],
                    label="effect outcome",
                )
            ),
        )


@dataclass(frozen=True, slots=True)
class DevelopmentFiringRecord(_DevelopmentRecordNoPickle, BaseTypedRecord):
    """One retained canonical firing and exact successor marking."""

    transition_identifier: CpnTransitionIdentifier
    predecessor_marking_identifier: CpnMarkingIdentifier
    successor_marking: CpnMarking

    def __post_init__(self) -> None:
        """Validate exact nominal firing coordinates."""
        if type(self.transition_identifier) is not CpnTransitionIdentifier:
            raise TypeError(
                "transition_identifier must be CpnTransitionIdentifier"
            )
        if (
            type(self.predecessor_marking_identifier)
            is not CpnMarkingIdentifier
        ):
            raise TypeError(
                "predecessor_marking_identifier must be CpnMarkingIdentifier"
            )
        if type(self.successor_marking) is not CpnMarking:
            raise TypeError("successor_marking must be CpnMarking")
        if (
            self.predecessor_marking_identifier
            == self.successor_marking.identifier
        ):
            raise ValueError("a firing must change the marking identifier")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return represented firing state."""
        return {
            "transition_identifier": self.transition_identifier.value,
            "predecessor_marking_identifier": (
                self.predecessor_marking_identifier.value
            ),
            "successor_marking": CpnMarkingState(
                marking=self.successor_marking
            ),
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one exact retained firing."""
        _DevelopmentStateReader.fields(
            values=values,
            expected={
                "transition_identifier",
                "predecessor_marking_identifier",
                "successor_marking",
            },
            label="firing record",
        )
        successor: Mapping[str, SerializableValue] = (
            _DevelopmentStateReader.mapping(
                value=values["successor_marking"],
                label="successor_marking",
            )
        )
        return cls(
            transition_identifier=CpnTransitionIdentifier(
                _DevelopmentStateReader.text(
                    value=values["transition_identifier"],
                    label="transition_identifier",
                )
            ),
            predecessor_marking_identifier=CpnMarkingIdentifier(
                _DevelopmentStateReader.text(
                    value=values["predecessor_marking_identifier"],
                    label="predecessor_marking_identifier",
                )
            ),
            successor_marking=CpnMarkingState.from_dict(successor).marking,
        )


@dataclass(frozen=True, slots=True)
class DevelopmentRunState(_DevelopmentRecordNoPickle, BaseTypedRecord):
    """Complete durable state for one deterministic development run."""

    task_reference: MothershipTaskReference
    run_identity: WorkflowRunIdentity
    initial_marking: CpnMarking
    current_marking: CpnMarking
    requests: tuple[DevelopmentEffectRequest, ...]
    results: tuple[DevelopmentEffectResult, ...]
    firings: tuple[DevelopmentFiringRecord, ...]
    revision: int

    def __post_init__(self) -> None:
        """Validate intrinsic history and current-state consistency."""
        if type(self.task_reference) is not MothershipTaskReference:
            raise TypeError("task_reference must be MothershipTaskReference")
        if type(self.run_identity) is not WorkflowRunIdentity:
            raise TypeError("run_identity must be WorkflowRunIdentity")
        for field_name, item_type in (
            ("requests", DevelopmentEffectRequest),
            ("results", DevelopmentEffectResult),
            ("firings", DevelopmentFiringRecord),
        ):
            values: object = getattr(self, field_name)
            if type(values) is not tuple or any(
                type(item) is not item_type for item in values
            ):
                raise TypeError(
                    f"{field_name} must be a tuple of {item_type.__name__}"
                )
        if type(self.initial_marking) is not CpnMarking:
            raise TypeError("initial_marking must be CpnMarking")
        if type(self.current_marking) is not CpnMarking:
            raise TypeError("current_marking must be CpnMarking")
        if self.initial_marking.definition_identifier != (
            self.current_marking.definition_identifier
        ):
            raise ValueError("run markings must share one definition")
        if type(self.revision) is not int or self.revision < 0:
            raise ValueError("revision must be a nonnegative integer")
        if self.revision != len(self.firings) + len(self.results):
            raise ValueError(
                "revision must count committed firings and results"
            )
        if any(
            request.run_identity != self.run_identity
            for request in self.requests
        ):
            raise ValueError("effect requests must belong to the run")
        request_identities: tuple[WorkflowTransitionRequestIdentity, ...] = (
            tuple(request.identity for request in self.requests)
        )
        if len(set(request_identities)) != len(request_identities):
            raise ValueError("effect request identities must be unique")
        result_requests: tuple[WorkflowTransitionRequestIdentity, ...] = tuple(
            result.request_identity for result in self.results
        )
        if len(set(result_requests)) != len(result_requests):
            raise ValueError("each effect request admits at most one result")
        if any(
            identity not in request_identities for identity in result_requests
        ):
            raise ValueError("effect results must reference retained requests")
        expected_current: CpnMarking = (
            self.initial_marking
            if not self.firings
            else self.firings[-1].successor_marking
        )
        if self.current_marking != expected_current:
            raise ValueError(
                "current marking must equal the retained firing head"
            )
        predecessor: CpnMarking = self.initial_marking
        for firing in self.firings:
            if firing.predecessor_marking_identifier != predecessor.identifier:
                raise ValueError("firing history has a predecessor gap")
            predecessor = firing.successor_marking
        self._validate_deterministic_route()

    def _validate_deterministic_route(self) -> None:
        """Bind requests, results, and firings to one allowed route prefix."""
        boundary = (
            len(self.firings),
            len(self.requests),
            len(self.results),
        )
        if boundary not in _ROUTE_BOUNDARIES:
            raise ValueError(
                "development history must end at a durable route boundary"
            )
        actual_firings = tuple(
            firing.transition_identifier for firing in self.firings
        )
        if actual_firings != _FIRING_ROUTE[: len(actual_firings)]:
            raise ValueError(
                "firing history must be an exact deterministic route prefix"
            )
        for request, expected in zip(
            self.requests,
            _REQUEST_ROUTE[: len(self.requests)],
            strict=True,
        ):
            kind, attempt, transition_identifier = expected
            if (
                request.kind is not kind
                or request.attempt != attempt
                or request.dispatch_transition_identifier
                != transition_identifier
            ):
                raise ValueError(
                    "effect request does not match its deterministic dispatch"
                )
        for index, result in enumerate(self.results):
            if result.request_identity != self.requests[index].identity:
                raise ValueError(
                    "effect result does not match its deterministic request"
                )
            if result.outcome is not _RESULT_ROUTE[index]:
                raise ValueError(
                    "effect result does not authorize its admission firing"
                )
        self._validate_route_markings()

    def _validate_route_markings(self) -> None:
        """Require canonical initial state and exact phase-token prefixes."""
        from projectkoios.workflow.runtime.development.net import (
            DeterministicDevelopmentTaskNet,
        )

        net: DeterministicDevelopmentTaskNet = DeterministicDevelopmentTaskNet()
        expected_initial: CpnMarking = net.initial_marking(
            run_identity=self.run_identity
        )
        if self.initial_marking != expected_initial:
            raise ValueError(
                "initial marking must be the canonical development marking"
            )
        expected_place_identifiers: tuple[CpnPlaceIdentifier, ...] = tuple(
            place.identifier for place in net.definition.places
        )
        for firing, expected_phase in zip(
            self.firings,
            _SUCCESSOR_MARKING_ROUTE[: len(self.firings)],
            strict=True,
        ):
            marking: CpnMarking = firing.successor_marking
            if marking.definition_identifier != net.definition.identifier:
                raise ValueError(
                    "successor marking must use the development definition"
                )
            if (
                tuple(place.place_identifier for place in marking.places)
                != expected_place_identifiers
            ):
                raise ValueError(
                    "successor marking must retain the exact place inventory"
                )
            if net.phase(marking=marking) != expected_phase:
                raise ValueError(
                    "successor marking does not match its deterministic phase"
                )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the complete run through standard typed state."""
        return {
            "task_reference": self.task_reference,
            "run_identity": self.run_identity.value,
            "initial_marking": CpnMarkingState(marking=self.initial_marking),
            "current_marking": CpnMarkingState(marking=self.current_marking),
            "requests": list(self.requests),
            "results": list(self.results),
            "firings": list(self.firings),
            "revision": self.revision,
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one exact complete development-run state."""
        _DevelopmentStateReader.fields(
            values=values,
            expected={
                "task_reference",
                "run_identity",
                "initial_marking",
                "current_marking",
                "requests",
                "results",
                "firings",
                "revision",
            },
            label="development run state",
        )
        return cls(
            task_reference=MothershipTaskReference.from_dict(
                _DevelopmentStateReader.mapping(
                    value=values["task_reference"],
                    label="task_reference",
                )
            ),
            run_identity=WorkflowRunIdentity(
                _DevelopmentStateReader.text(
                    value=values["run_identity"],
                    label="run_identity",
                )
            ),
            initial_marking=CpnMarkingState.from_dict(
                _DevelopmentStateReader.mapping(
                    value=values["initial_marking"],
                    label="initial_marking",
                )
            ).marking,
            current_marking=CpnMarkingState.from_dict(
                _DevelopmentStateReader.mapping(
                    value=values["current_marking"],
                    label="current_marking",
                )
            ).marking,
            requests=tuple(
                DevelopmentEffectRequest.from_dict(
                    _DevelopmentStateReader.mapping(
                        value=item,
                        label="effect request",
                    )
                )
                for item in _DevelopmentStateReader.list_value(
                    value=values["requests"],
                    label="requests",
                )
            ),
            results=tuple(
                DevelopmentEffectResult.from_dict(
                    _DevelopmentStateReader.mapping(
                        value=item,
                        label="effect result",
                    )
                )
                for item in _DevelopmentStateReader.list_value(
                    value=values["results"],
                    label="results",
                )
            ),
            firings=tuple(
                DevelopmentFiringRecord.from_dict(
                    _DevelopmentStateReader.mapping(
                        value=item,
                        label="firing record",
                    )
                )
                for item in _DevelopmentStateReader.list_value(
                    value=values["firings"],
                    label="firings",
                )
            ),
            revision=_DevelopmentStateReader.integer(
                value=values["revision"],
                label="revision",
            ),
        )

    def result_for(
        self,
        *,
        request: DevelopmentEffectRequest,
    ) -> DevelopmentEffectResult | None:
        """Return the retained result for one request when present."""
        if type(request) is not DevelopmentEffectRequest:
            raise TypeError("request must be DevelopmentEffectRequest")
        return next(
            (
                result
                for result in self.results
                if result.request_identity == request.identity
            ),
            None,
        )

    @property
    def pending_request(self) -> DevelopmentEffectRequest | None:
        """Return the newest request lacking a retained result."""
        return next(
            (
                request
                for request in reversed(self.requests)
                if self.result_for(request=request) is None
            ),
            None,
        )


class _DevelopmentStateReader:
    """Decode exact typed values used by development-run records."""

    @staticmethod
    def fields(
        *,
        values: Mapping[str, SerializableValue],
        expected: set[str],
        label: str,
    ) -> None:
        """Require one exact field inventory."""
        if set(values) != expected:
            raise ValueError(f"{label} fields do not match the closed schema")

    @staticmethod
    def mapping(
        *,
        value: SerializableValue,
        label: str,
    ) -> Mapping[str, SerializableValue]:
        """Require one string-keyed typed mapping."""
        if not isinstance(value, Mapping) or any(
            type(key) is not str for key in value
        ):
            raise TypeError(f"{label} must be a string-keyed mapping")
        return value

    @staticmethod
    def list_value(
        *,
        value: SerializableValue,
        label: str,
    ) -> list[SerializableValue]:
        """Require one typed-value list."""
        if type(value) is not list:
            raise TypeError(f"{label} must be a list")
        return value

    @staticmethod
    def text(
        *,
        value: object,
        label: str,
    ) -> str:
        """Require one bounded nonempty built-in string."""
        if type(value) is not str:
            raise TypeError(f"{label} must be a string")
        if not value or len(value) > _MAX_TEXT_CHARACTERS:
            raise ValueError(f"{label} must be nonempty and bounded")
        return value

    @staticmethod
    def integer(
        *,
        value: SerializableValue,
        label: str,
    ) -> int:
        """Require one exact built-in integer."""
        if type(value) is not int:
            raise TypeError(f"{label} must be an integer")
        return value

    @staticmethod
    def digest(
        *,
        value: object,
        label: str,
    ) -> str:
        """Require one lowercase SHA-256-shaped string."""
        text: str = _DevelopmentStateReader.text(value=value, label=label)
        if len(text) != 64 or any(character not in _HEX for character in text):
            raise ValueError(f"{label} must be 64 lowercase hex")
        return text

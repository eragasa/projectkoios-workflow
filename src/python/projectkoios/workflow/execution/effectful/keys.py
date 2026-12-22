"""Deterministic keys for effectful Workflow execution."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.petrinet.cpn.binding.state import BindingState
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue
from projectkoios.workflow.sdk.identities import (
    WorkflowAttemptIdentity,
    WorkflowOccurrenceIdentity,
    WorkflowPayloadCodecIdentity,
    WorkflowPayloadOwnerIdentity,
    WorkflowPayloadRepresentationIdentity,
    WorkflowPayloadSchemaIdentity,
    WorkflowPayloadTypeIdentity,
)
from projectkoios.workflow.sdk.payloads import WorkflowInlinePayload
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowCanonicalCpnDefinitionIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowRunIdentity,
)

RUNTIME_KEY_VERSION: str = "projectkoios.workflow.effectful-runtime-key:1"
HISTORY_CONTRACT_VERSION: str = "projectkoios.workflow.effectful-history:1"

_MAX_REFERENCE_CHARACTERS: int = 4_096
_SERIALIZER: TypedJsonMappingSerializer = TypedJsonMappingSerializer()


@dataclass(frozen=True, slots=True, kw_only=True)
class _Reference(BaseTypedRecord):
    """Provide the bounded lexical state shared by opaque references.

    Parameters
    ----------
    value
        Nonempty opaque lexical reference within the hard character bound.
    """

    value: str

    def __post_init__(self) -> None:
        """Validate one nonempty bounded opaque reference.

        Raises
        ------
        TypeError
            ``value`` is not a built-in string.
        ValueError
            ``value`` is empty or exceeds the reference bound.
        """
        super().__post_init__()
        if type(self.value) is not str:
            raise TypeError(f"{type(self).__name__} must be a built-in str")
        if not self.value or len(self.value) > _MAX_REFERENCE_CHARACTERS:
            raise ValueError(
                f"{type(self).__name__} must be nonempty and bounded"
            )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the one-field canonical reference mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Mapping containing the exact lexical reference value.
        """
        return {"value": self.value}

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        """Construct an opaque reference from its closed mapping.

        Parameters
        ----------
        values
            Mapping containing exactly one string ``value`` field.

        Returns
        -------
        Self
            Reconstructed nominal reference.

        Raises
        ------
        TypeError
            ``value`` is not a built-in string.
        ValueError
            The field set or reference value is invalid.
        """
        if set(values) != {"value"}:
            raise ValueError(f"{cls.__name__} fields differ from the contract")
        value: SerializableValue = values["value"]
        if type(value) is not str:
            raise TypeError("value must be a built-in str")
        return cls(value=value)


@dataclass(frozen=True, slots=True, kw_only=True)
class _Digest(BaseTypedRecord):
    """Provide the canonical digest state shared by semantic keys.

    Parameters
    ----------
    value
        Exact lowercase SHA-256 hexadecimal digest.
    """

    value: str

    def __post_init__(self) -> None:
        """Validate one lowercase SHA-256 digest.

        Raises
        ------
        ValueError
            ``value`` is not an exact lowercase SHA-256 hexadecimal digest.
        """
        super().__post_init__()
        if (
            type(self.value) is not str
            or len(self.value) != 64
            or self.value != self.value.lower()
            or any(
                character not in "0123456789abcdef" for character in self.value
            )
        ):
            raise ValueError(
                f"{type(self).__name__} must be a lowercase SHA-256 digest"
            )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the one-field canonical digest mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Mapping containing the exact lowercase digest.
        """
        return {"value": self.value}

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        """Construct a semantic key from its closed digest mapping.

        Parameters
        ----------
        values
            Mapping containing exactly one string ``value`` field.

        Returns
        -------
        Self
            Reconstructed nominal semantic key.

        Raises
        ------
        TypeError
            ``value`` is not a built-in string.
        ValueError
            The field set or digest value is invalid.
        """
        if set(values) != {"value"}:
            raise ValueError(f"{cls.__name__} fields differ from the contract")
        value: SerializableValue = values["value"]
        if type(value) is not str:
            raise TypeError("value must be a built-in str")
        return cls(value=value)


@dataclass(frozen=True, slots=True, kw_only=True)
class HistoryKey(_Digest):
    """Identify one generic effectful-history stream.

    Parameters
    ----------
    value
        Exact lowercase history-stream digest.
    """

    @classmethod
    def from_run(cls, *, run: WorkflowRunIdentity) -> HistoryKey:
        """Derive the one history key admitted for a Workflow run.

        Parameters
        ----------
        run
            Exact admitted Workflow run identity.

        Returns
        -------
        HistoryKey
            Deterministic key for the run's generic history stream.

        Raises
        ------
        TypeError
            ``run`` is not an exact Workflow run identity.
        """
        if type(run) is not WorkflowRunIdentity:
            raise TypeError("run must be WorkflowRunIdentity")
        # Bind the stream key to both the caller-owned run identity and the
        # current generic-history contract so incompatible histories cannot
        # share an address after a contract change.
        return cls(
            value=hashlib.sha256(
                _SERIALIZER.serialize(
                    record={
                        "run": run.value,
                        "history_contract_version": HISTORY_CONTRACT_VERSION,
                    }
                )
            ).hexdigest()
        )

    def event(
        self,
        *,
        sequence: int,
        predecessor: EventKey | None,
        kind: str,
        body: Mapping[str, SerializableValue],
    ) -> EventKey:
        """Derive one predecessor-linked event key in this history.

        Parameters
        ----------
        sequence
            Zero-based contiguous event sequence.
        predecessor
            Previous event key, or ``None`` for admission.
        kind
            Closed wire event kind.
        body
            Canonical event-body mapping.

        Returns
        -------
        EventKey
            Deterministic key for the complete event preimage.

        Raises
        ------
        TypeError
            A preimage component has the wrong type.
        ValueError
            A sequence or lexical component is invalid.
        """
        if type(sequence) is not int:
            raise TypeError("sequence must be a built-in int")
        if sequence < 0:
            raise ValueError("sequence must be nonnegative")
        if predecessor is not None and type(predecessor) is not EventKey:
            raise TypeError("predecessor must be EventKey")
        if type(kind) is not str:
            raise TypeError("kind must be a built-in str")
        if not kind or len(kind) > _MAX_REFERENCE_CHARACTERS:
            raise ValueError("kind must be nonempty and bounded")
        if not isinstance(body, Mapping):
            raise TypeError("body must be a mapping")
        # Include predecessor and sequence in the digest to make reordering,
        # truncation, and branch substitution observable without retaining a
        # second mutable index.
        return EventKey(
            value=hashlib.sha256(
                _SERIALIZER.serialize(
                    record={
                        "history": self.value,
                        "sequence": sequence,
                        "predecessor": (
                            None if predecessor is None else predecessor.value
                        ),
                        "kind": kind,
                        "body": body,
                        "history_contract_version": HISTORY_CONTRACT_VERSION,
                    }
                )
            ).hexdigest()
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class BindingKey(_Digest):
    """Identify one exact selected CPN binding state.

    Parameters
    ----------
    value
        Exact lowercase selected-binding digest.
    """

    @classmethod
    def from_state(cls, *, state: BindingState) -> BindingKey:
        """Derive the key for one exact canonical binding state.

        Parameters
        ----------
        state
            Canonical CPN binding state.

        Returns
        -------
        BindingKey
            Deterministic digest of the binding state and key version.

        Raises
        ------
        TypeError
            ``state`` is not an exact ``BindingState``.
        """
        if type(state) is not BindingState:
            raise TypeError("state must be BindingState")
        # Hash the canonical BindingState rather than the live CPN object so
        # identity production stays portable across execution engines.
        return cls(
            value=hashlib.sha256(
                _SERIALIZER.serialize(
                    record={
                        "binding": state.to_dict(),
                        "runtime_key_version": RUNTIME_KEY_VERSION,
                    }
                )
            ).hexdigest()
        )

    def occurrence(
        self,
        *,
        run: WorkflowRunIdentity,
        plan: WorkflowExecutionPlanIdentity,
        cpn: WorkflowCanonicalCpnDefinitionIdentity,
        transition: CpnTransitionName,
        marking: CpnMarkingIdentifier,
        marking_revision: int,
        ordinal: int,
    ) -> WorkflowOccurrenceIdentity:
        """Derive the occurrence identity for this selected binding.

        Parameters
        ----------
        run, plan, cpn, transition, marking
            Exact admitted run and selected CPN position identities.
        marking_revision
            Nonnegative revision of the predecessor marking.
        ordinal
            Nonnegative occurrence ordinal in the run history.

        Returns
        -------
        WorkflowOccurrenceIdentity
            Deterministic nominal occurrence identity.

        Raises
        ------
        TypeError
            A preimage component has the wrong nominal type.
        ValueError
            A revision or ordinal is negative.
        """
        value: object
        expected_type: type[object]
        label: str
        for value, expected_type, label in (
            (run, WorkflowRunIdentity, "run"),
            (plan, WorkflowExecutionPlanIdentity, "plan"),
            (cpn, WorkflowCanonicalCpnDefinitionIdentity, "cpn"),
            (transition, CpnTransitionName, "transition"),
            (marking, CpnMarkingIdentifier, "marking"),
        ):
            if type(value) is not expected_type:
                raise TypeError(f"{label} must be {expected_type.__name__}")
        if type(marking_revision) is not int:
            raise TypeError("marking_revision must be a built-in int")
        if marking_revision < 0:
            raise ValueError("marking_revision must be nonnegative")
        if type(ordinal) is not int:
            raise TypeError("ordinal must be a built-in int")
        if ordinal < 0:
            raise ValueError("ordinal must be nonnegative")
        # The occurrence preimage names the exact scheduled CPN position and
        # selected binding. It deliberately excludes attempt authorization and
        # owner state so authorized retries reuse one durable occurrence.
        digest: str = hashlib.sha256(
            _SERIALIZER.serialize(
                record={
                    "run": run.value,
                    "plan": plan.value,
                    "cpn": cpn.value,
                    "transition": transition.value,
                    "binding": self.value,
                    "marking": marking.value,
                    "marking_revision": marking_revision,
                    "ordinal": ordinal,
                    "runtime_key_version": RUNTIME_KEY_VERSION,
                }
            )
        ).hexdigest()
        return WorkflowOccurrenceIdentity(
            "projectkoios.workflow.effectful-occurrence:1:" + digest
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class RequestCommitment(_Digest):
    """Identify one acyclic pre-intent request commitment.

    Parameters
    ----------
    value
        Exact lowercase request-commitment digest.
    """

    @classmethod
    def from_request(
        cls,
        *,
        implementation: str,
        occurrence: WorkflowOccurrenceIdentity,
        ordinal: int,
        authorization: AuthorizationReference,
        inputs: tuple[InputWitness, ...],
    ) -> RequestCommitment:
        """Derive a commitment before attempt and intent construction.

        Parameters
        ----------
        implementation
            Exact compiler binding content identity.
        occurrence
            Retained effectful occurrence identity.
        ordinal
            Proposed nonnegative attempt ordinal.
        authorization
            Opaque separately owned authorization reference.
        inputs
            Exact ordered compact input witnesses.

        Returns
        -------
        RequestCommitment
            Deterministic acyclic pre-intent commitment.

        Raises
        ------
        TypeError
            A preimage component has the wrong type.
        ValueError
            A lexical value, ordinal, or witness-role set is invalid.
        """
        if type(implementation) is not str:
            raise TypeError("implementation must be a built-in str")
        if (
            not implementation
            or len(implementation) > _MAX_REFERENCE_CHARACTERS
        ):
            raise ValueError("implementation must be nonempty and bounded")
        if type(occurrence) is not WorkflowOccurrenceIdentity:
            raise TypeError("occurrence must be WorkflowOccurrenceIdentity")
        if type(ordinal) is not int:
            raise TypeError("ordinal must be a built-in int")
        if ordinal < 0:
            raise ValueError("ordinal must be nonnegative")
        if type(authorization) is not AuthorizationReference:
            raise TypeError("authorization must be AuthorizationReference")
        if type(inputs) is not tuple or any(
            type(item) is not InputWitness for item in inputs
        ):
            raise TypeError("inputs must be a tuple of InputWitness")
        roles: tuple[str, ...] = tuple(item.role for item in inputs)
        if len(set(roles)) != len(roles):
            raise ValueError("input witness roles must be unique")
        # Commit payload witnesses before deriving the attempt identity. This
        # breaks the otherwise cyclic dependency between SDK intent content and
        # the attempt identifier transported inside that intent.
        return cls(
            value=hashlib.sha256(
                _SERIALIZER.serialize(
                    record={
                        "implementation": implementation,
                        "occurrence": occurrence.value,
                        "ordinal": ordinal,
                        "authorization": authorization.value,
                        "inputs": tuple(item.to_dict() for item in inputs),
                        "runtime_key_version": RUNTIME_KEY_VERSION,
                    }
                )
            ).hexdigest()
        )

    def attempt(
        self,
        *,
        occurrence: WorkflowOccurrenceIdentity,
        implementation: str,
        ordinal: int,
        authorization: AuthorizationReference,
    ) -> WorkflowAttemptIdentity:
        """Derive the attempt identity committed by this request.

        Parameters
        ----------
        occurrence
            Retained occurrence identity.
        implementation
            Exact compiler binding content identity.
        ordinal
            Nonnegative attempt ordinal.
        authorization
            Opaque authorization reference included in the commitment.

        Returns
        -------
        WorkflowAttemptIdentity
            Deterministic nominal attempt identity.

        Raises
        ------
        TypeError
            A preimage component has the wrong type.
        ValueError
            A lexical value or ordinal is invalid.
        """
        if type(occurrence) is not WorkflowOccurrenceIdentity:
            raise TypeError("occurrence must be WorkflowOccurrenceIdentity")
        if type(implementation) is not str:
            raise TypeError("implementation must be a built-in str")
        if (
            not implementation
            or len(implementation) > _MAX_REFERENCE_CHARACTERS
        ):
            raise ValueError("implementation must be nonempty and bounded")
        if type(ordinal) is not int:
            raise TypeError("ordinal must be a built-in int")
        if ordinal < 0:
            raise ValueError("ordinal must be nonnegative")
        if type(authorization) is not AuthorizationReference:
            raise TypeError("authorization must be AuthorizationReference")
        # Authorization and request commitment are identity inputs, but they
        # remain opaque correlation values; deriving an attempt never confers
        # permission to invoke the operation owner.
        digest: str = hashlib.sha256(
            _SERIALIZER.serialize(
                record={
                    "occurrence": occurrence.value,
                    "implementation": implementation,
                    "ordinal": ordinal,
                    "authorization": authorization.value,
                    "commitment": self.value,
                    "runtime_key_version": RUNTIME_KEY_VERSION,
                }
            )
        ).hexdigest()
        return WorkflowAttemptIdentity(
            "projectkoios.workflow.effectful-attempt:1:" + digest
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class EventKey(_Digest):
    """Identify one exact generic history event.

    Parameters
    ----------
    value
        Exact lowercase event digest.
    """


@dataclass(frozen=True, slots=True, kw_only=True)
class RepositoryReference(_Reference):
    """Identify the one generic-history repository authority for a run.

    Parameters
    ----------
    value
        Nonempty opaque repository reference.
    """


@dataclass(frozen=True, slots=True, kw_only=True)
class AuthorizationReference(_Reference):
    """Correlate one separately owned attempt authorization.

    Parameters
    ----------
    value
        Nonempty opaque authorization reference.
    """


@dataclass(frozen=True, slots=True, kw_only=True)
class OwnerReference(_Reference):
    """Correlate one immutable record retained by the operation owner.

    Parameters
    ----------
    value
        Nonempty opaque owner-record reference.
    """


@dataclass(frozen=True, slots=True, kw_only=True)
class FailureReference(_Reference):
    """Correlate one repository, loader, or scheduling failure.

    Parameters
    ----------
    value
        Nonempty opaque failure reference.
    """


@dataclass(frozen=True, slots=True, kw_only=True)
class InputWitness(BaseTypedRecord):
    """Retain payload semantics without retaining owner payload bytes.

    Parameters
    ----------
    role
        Unique descriptor input role.
    owner_identity, payload_type_identity, schema_identity
        Exact owner, payload-type, and schema identities.
    codec_identity, representation_identity
        Exact codec and representation identities.
    media_type
        Exact payload media type.
    byte_length
        Positive payload byte length.
    payload_sha256
        Lowercase SHA-256 digest of the omitted payload bytes.
    """

    role: str
    owner_identity: WorkflowPayloadOwnerIdentity
    payload_type_identity: WorkflowPayloadTypeIdentity
    schema_identity: WorkflowPayloadSchemaIdentity
    codec_identity: WorkflowPayloadCodecIdentity
    representation_identity: WorkflowPayloadRepresentationIdentity
    media_type: str
    byte_length: int
    payload_sha256: str

    def __post_init__(self) -> None:
        """Validate compact payload semantics without retaining bytes.

        Raises
        ------
        ValueError
            A lexical field, byte length, or payload digest is invalid.
        """
        super().__post_init__()
        if not self.role or len(self.role) > 256:
            raise ValueError("role must be nonempty and bounded")
        if not self.media_type or len(self.media_type) > 256:
            raise ValueError("media_type must be nonempty and bounded")
        if self.byte_length < 1:
            raise ValueError("byte_length must be positive")
        if (
            len(self.payload_sha256) != 64
            or self.payload_sha256 != self.payload_sha256.lower()
            or any(
                character not in "0123456789abcdef"
                for character in self.payload_sha256
            )
        ):
            raise ValueError(
                "payload_sha256 must be a lowercase SHA-256 digest"
            )

    @classmethod
    def from_payload(cls, *, payload: WorkflowInlinePayload) -> InputWitness:
        """Construct the compact witness for one exact inline payload.

        Parameters
        ----------
        payload
            Exact bounded SDK inline payload.

        Returns
        -------
        InputWitness
            Compact semantic witness excluding payload bytes.

        Raises
        ------
        TypeError
            ``payload`` is not an exact ``WorkflowInlinePayload``.
        """
        if type(payload) is not WorkflowInlinePayload:
            raise TypeError("payload must be WorkflowInlinePayload")
        # Retain only payload interpretation and digest metadata. Owner bytes
        # stay at the materialization/owner boundary and never enter generic
        # Workflow history.
        return cls(
            role=payload.role,
            owner_identity=payload.owner_identity,
            payload_type_identity=payload.payload_type_identity,
            schema_identity=payload.schema_identity,
            codec_identity=payload.codec_identity,
            representation_identity=payload.representation_identity,
            media_type=payload.media_type,
            byte_length=payload.byte_length,
            payload_sha256=payload.payload_sha256,
        )

    def matches_payload(self, *, payload: WorkflowInlinePayload) -> bool:
        """Return whether one payload has exactly these retained semantics.

        Parameters
        ----------
        payload
            Candidate SDK inline payload.

        Returns
        -------
        bool
            ``True`` only when every compact witness field matches.
        """
        return type(payload) is WorkflowInlinePayload and self == type(
            self
        ).from_payload(payload=payload)

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the canonical compact payload-witness mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Exact payload identities, metadata, length, and digest.
        """
        return {
            "role": self.role,
            "owner_identity": self.owner_identity.value,
            "payload_type_identity": self.payload_type_identity.value,
            "schema_identity": self.schema_identity.value,
            "codec_identity": self.codec_identity.value,
            "representation_identity": self.representation_identity.value,
            "media_type": self.media_type,
            "byte_length": self.byte_length,
            "payload_sha256": self.payload_sha256,
        }

    @classmethod
    def from_mapping(
        cls, values: Mapping[str, SerializableValue]
    ) -> InputWitness:
        """Construct one input witness from a closed canonical mapping.

        Parameters
        ----------
        values
            Mapping containing the exact witness field set.

        Returns
        -------
        InputWitness
            Reconstructed compact payload witness.

        Raises
        ------
        TypeError
            A represented field has the wrong type.
        ValueError
            The field set or witness value is invalid.
        """
        expected: set[str] = {
            "role",
            "owner_identity",
            "payload_type_identity",
            "schema_identity",
            "codec_identity",
            "representation_identity",
            "media_type",
            "byte_length",
            "payload_sha256",
        }
        if set(values) != expected:
            raise ValueError(
                "effectful input witness fields differ from the contract"
            )
        role: SerializableValue = values["role"]
        owner_identity: SerializableValue = values["owner_identity"]
        payload_type_identity: SerializableValue = values[
            "payload_type_identity"
        ]
        schema_identity: SerializableValue = values["schema_identity"]
        codec_identity: SerializableValue = values["codec_identity"]
        representation_identity: SerializableValue = values[
            "representation_identity"
        ]
        media_type: SerializableValue = values["media_type"]
        byte_length: SerializableValue = values["byte_length"]
        payload_sha256: SerializableValue = values["payload_sha256"]
        if type(role) is not str:
            raise TypeError("role must be a built-in str")
        if type(owner_identity) is not str:
            raise TypeError("owner_identity must be a built-in str")
        if type(payload_type_identity) is not str:
            raise TypeError("payload_type_identity must be a built-in str")
        if type(schema_identity) is not str:
            raise TypeError("schema_identity must be a built-in str")
        if type(codec_identity) is not str:
            raise TypeError("codec_identity must be a built-in str")
        if type(representation_identity) is not str:
            raise TypeError("representation_identity must be a built-in str")
        if type(media_type) is not str:
            raise TypeError("media_type must be a built-in str")
        if type(byte_length) is not int:
            raise TypeError("byte_length must be a built-in int")
        if type(payload_sha256) is not str:
            raise TypeError("payload_sha256 must be a built-in str")
        return cls(
            role=role,
            owner_identity=WorkflowPayloadOwnerIdentity(owner_identity),
            payload_type_identity=WorkflowPayloadTypeIdentity(
                payload_type_identity
            ),
            schema_identity=WorkflowPayloadSchemaIdentity(schema_identity),
            codec_identity=WorkflowPayloadCodecIdentity(codec_identity),
            representation_identity=WorkflowPayloadRepresentationIdentity(
                representation_identity
            ),
            media_type=media_type,
            byte_length=byte_length,
            payload_sha256=payload_sha256,
        )


__all__: tuple[str, ...] = ()

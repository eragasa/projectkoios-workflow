"""Bind pure run admission to a compiler root and canonical initial marking.

A reconstructed header establishes internal consistency, not provenance of a
caller-supplied plan. No mutable plan, registry or owner payload is retained.
"""

from __future__ import annotations

import dataclasses
import hashlib
from typing import Self

from projectkoios.petrinet.cpn import markings, validation
from projectkoios.petrinet.cpn.place import name
from projectkoios.serialization import records
from projectkoios.workflow.compilation import (
    cpn_execution_profile,
)
from projectkoios.workflow.compilation import (
    pure_action_cpn_marking_representation as representation,
)
from projectkoios.workflow.execution.pure import records as pure
from projectkoios.workflow.execution.pure.durable import (
    _field_reader,
    _hashing,
    digests,
    errors,
)
from projectkoios.workflow.sdk.workflow import identities

__all__ = ("RunHeader", "MAX_TRANSITIONS", "CONTRACT_VERSION")

CONTRACT_VERSION: int = 1
MAX_TRANSITIONS: int = 100_000
# A terminal inventory cannot exceed the marking profile's place bound.
_MAX_PLACES: int = 65_536


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class RunHeader(records.BaseTypedRecord):
    """Represent RUN_STARTED with the exact initial marking and admission.

    Parameters
    ----------
    run_id
        Caller-issued run key.
    closure_id
        Versioned content identifier of the root and ordered plan inventory.
    declared_root_id, compiled_plan_id
        Declared root and independently selected compiler plan; must agree.
    definition_id
        Exact compiled CPN definition commitment.
    execution_profile_id
        Semantic profile retained by that plan.
    terminal_place_names
        Nonempty, ordered completion policy, never lexically resorted.
    initial_marking
        Complete starting marking, represented through the Workflow profile.
    maximum_transition_count
        Inclusive firing budget, from one through 100,000.
    """

    run_id: identities.WorkflowRunIdentity
    closure_id: identities.WorkflowExecutionPlanClosureIdentity
    declared_root_id: identities.WorkflowExecutionPlanIdentity
    compiled_plan_id: identities.WorkflowExecutionPlanIdentity
    definition_id: identities.WorkflowCanonicalCpnDefinitionIdentity
    execution_profile_id: identities.WorkflowCpnExecutionProfileIdentity
    terminal_place_names: tuple[name.CpnPlaceName, ...]
    initial_marking: markings.CpnMarking
    maximum_transition_count: int
    digest: digests.RunHeaderDigest = dataclasses.field(init=False)
    initial_marking_sha256: str = dataclasses.field(init=False)

    def __post_init__(self) -> None:
        """Verify admission invariants before deriving either digest.

        Raises
        ------
        TypeError
            A nominal type or primitive differs from the declared schema.
        ValueError
            The root, terminal policy, bounds or marking is inconsistent.
        errors.IncompatibleProfile
            The installed CPN semantics cannot interpret this plan.
        """
        super().__post_init__()
        if self.declared_root_id != self.compiled_plan_id:
            raise ValueError("declared root differs from compiler plan")
        if self.execution_profile_id != (
            cpn_execution_profile.WORKFLOW_CPN_EXECUTION_PROFILE_V1.identity
        ):
            raise errors.IncompatibleProfile("unsupported execution profile")
        if not 1 <= self.maximum_transition_count <= MAX_TRANSITIONS:
            raise ValueError("transition bound must be in 1..100000")
        terminals: set[name.CpnPlaceName] = set(self.terminal_place_names)
        if (
            not 1 <= len(terminals) <= _MAX_PLACES
            or len(terminals) != len(self.terminal_place_names)
            or not terminals.issubset(
                place.place_name for place in self.initial_marking.places
            )
        ):
            raise ValueError("invalid terminal place inventory")
        wire: bytes = (
            representation.ExperimentalWorkflowCpnMarkingEncoder().encode(
                marking=self.initial_marking
            )
        )
        object.__setattr__(
            self,
            "initial_marking_sha256",
            hashlib.sha256(data=wire).hexdigest(),
        )
        object.__setattr__(
            self,
            "digest",
            digests.RunHeaderDigest(
                value=_hashing.DurableRecordHasher().compute_digest(
                    domain="run-header", fields=self._digest_fields()
                )
            ),
        )

    @classmethod
    def from_plan(
        cls,
        *,
        plan: pure.WorkflowPurePlan,
        run_id: identities.WorkflowRunIdentity,
        initial_marking: markings.CpnMarking,
        maximum_transition_count: int,
    ) -> Self:
        """Capture the compiler root without retaining deployment state.

        Parameters
        ----------
        plan
            Admitted pure plan whose definition governs the initial marking.
        run_id
            Caller-issued run key.
        initial_marking
            Complete marking to validate against the compiled definition.
        maximum_transition_count
            Run-specific transition limit.

        Returns
        -------
        Self
            Immutable starting payload for this exact admission.

        Raises
        ------
        TypeError
            The plan or marking has the wrong nominal type.
        ValueError
            Marking and definition disagree or admission is invalid.
        """
        if type(plan) is not pure.WorkflowPurePlan:
            raise TypeError("expected an exact pure plan")
        if (
            validation.CpnMarkingValidator()
            .execute(definition=plan.definition, marking=initial_marking)
            .issues
        ):
            raise ValueError("initial marking differs from compiled definition")
        return cls(
            run_id=run_id,
            closure_id=plan.execution_plan_closure.identity,
            declared_root_id=plan.execution_plan_closure.root_execution_plan_identity,
            compiled_plan_id=plan.execution_plan.identity,
            definition_id=plan.execution_plan.compiled_cpn_definition.identity,
            execution_profile_id=plan.execution_plan.cpn_execution_profile.identity,
            terminal_place_names=plan.terminal_place_names,
            initial_marking=initial_marking,
            maximum_transition_count=maximum_transition_count,
        )

    @property
    def maximum_event_count(self) -> int:
        """Bound the entire stream using this run's admitted firing budget.

        Returns
        -------
        int
            Start and settlement plus at most one request and one commit
            per permitted firing, independent of graph size and cycles.
        """
        return 2 * self.maximum_transition_count + 2

    def _digest_fields(self) -> _field_reader.RecordMapping:
        """Return the semantic preimage, committing to marking bytes by hash.

        Returns
        -------
        _field_reader.RecordMapping
            Closed fields excluding the header digest and inline document.
        """
        return {
            "contract_version": CONTRACT_VERSION,
            "run_identity": self.run_id.value,
            "closure_identity": self.closure_id.value,
            "root_identity": self.declared_root_id.value,
            "plan_identity": self.compiled_plan_id.value,
            "definition_identity": self.definition_id.value,
            "execution_profile_identity": self.execution_profile_id.value,
            "terminal_place_names": tuple(
                place.value for place in self.terminal_place_names
            ),
            "initial_marking_identifier": self.initial_marking.identifier.value,
            "initial_marking_sha256": self.initial_marking_sha256,
            "marking_profile_identity": (
                representation.ExperimentalWorkflowCpnMarkingEncoder().profile_identity.value
            ),
            "maximum_transition_count": self.maximum_transition_count,
        }

    def _mapping(self) -> _field_reader.RecordMapping:
        """Return complete typed state, preserving the exact UTF-8 document.

        Returns
        -------
        _field_reader.RecordMapping
            Admission plus its digest and the canonical initial marking.
        """
        encoder: representation.ExperimentalWorkflowCpnMarkingEncoder = (
            representation.ExperimentalWorkflowCpnMarkingEncoder()
        )
        return {
            **self._digest_fields(),
            "identity": self.digest.value,
            "initial_marking_json": encoder.encode(
                marking=self.initial_marking
            ).decode(encoding="utf-8"),
        }

    @classmethod
    def from_mapping(cls, values: _field_reader.RecordMapping) -> Self:
        """Reconstruct a header without trusting stored derived fields.

        Parameters
        ----------
        values
            Complete typed state with an exact canonical marking document.

        Returns
        -------
        Self
            Internally checked admission, not a substitute for plan matching.

        Raises
        ------
        TypeError
            A represented field has the wrong type.
        ValueError
            State is incomplete, noncanonical or inconsistent.
        errors.IncompatibleProfile
            The contract or a representation profile is unsupported.
        """
        fields: _field_reader.RecordFieldReader = (
            _field_reader.RecordFieldReader(
                values=values,
                expected={
                    "contract_version",
                    "run_identity",
                    "closure_identity",
                    "root_identity",
                    "plan_identity",
                    "definition_identity",
                    "execution_profile_identity",
                    "terminal_place_names",
                    "initial_marking_identifier",
                    "initial_marking_sha256",
                    "marking_profile_identity",
                    "maximum_transition_count",
                    "identity",
                    "initial_marking_json",
                },
            )
        )
        if fields.read_integer(name="contract_version") != CONTRACT_VERSION:
            raise errors.IncompatibleProfile("unsupported durable contract")
        decoder: representation.ExperimentalWorkflowCpnMarkingDecoder = (
            representation.ExperimentalWorkflowCpnMarkingDecoder()
        )
        if (
            fields.read_string(name="marking_profile_identity")
            != decoder.profile_identity.value
        ):
            raise errors.IncompatibleProfile("unsupported marking profile")
        header: Self = cls(
            run_id=identities.WorkflowRunIdentity(
                value=fields.read_string(name="run_identity")
            ),
            closure_id=identities.WorkflowExecutionPlanClosureIdentity(
                value=fields.read_string(name="closure_identity")
            ),
            declared_root_id=identities.WorkflowExecutionPlanIdentity(
                value=fields.read_string(name="root_identity")
            ),
            compiled_plan_id=identities.WorkflowExecutionPlanIdentity(
                value=fields.read_string(name="plan_identity")
            ),
            definition_id=identities.WorkflowCanonicalCpnDefinitionIdentity(
                value=fields.read_string(name="definition_identity")
            ),
            execution_profile_id=identities.WorkflowCpnExecutionProfileIdentity(
                value=fields.read_string(name="execution_profile_identity")
            ),
            terminal_place_names=tuple(
                name.CpnPlaceName(value=place)
                for place in fields.read_strings(
                    name="terminal_place_names", maximum=_MAX_PLACES
                )
            ),
            initial_marking=decoder.decode(
                value=fields.read_string(name="initial_marking_json").encode(
                    encoding="utf-8"
                )
            ),
            maximum_transition_count=fields.read_integer(
                name="maximum_transition_count"
            ),
        )
        if (
            fields.read_string(name="identity") != header.digest.value
            or fields.read_string(name="initial_marking_sha256")
            != header.initial_marking_sha256
            or fields.read_string(name="initial_marking_identifier")
            != header.initial_marking.identifier.value
        ):
            raise ValueError("stored header commitment differs from admission")
        return header

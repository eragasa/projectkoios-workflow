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
from projectkoios.workflow.execution.pure.durable import _fields
from projectkoios.workflow.sdk import _validation
from projectkoios.workflow.sdk.workflow import identities

CONTRACT_VERSION: int = 1
# A terminal inventory cannot exceed the marking profile's place bound.
_MAX_PLACES: int = 65_536


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class RunHeaderIdentity:
    """Hold the run admission digest, distinct from the start event digest.

    Parameters
    ----------
    value
        Lowercase SHA-256 of the domain-separated admission mapping.
    """

    value: str

    def __post_init__(self) -> None:
        """Reject noncanonical digest spellings before event construction."""
        _validation.validate_sha256(value=self.value, label="header identity")


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowDurablePureRunHeader(records.BaseTypedRecord):
    """Represent RUN_STARTED with the exact initial marking and admission.

    Parameters
    ----------
    run_identity
        Caller-issued run key.
    closure_identity
        Compiler digest of the declared root and ordered plan inventory.
    root_identity, plan_identity
        Declared root and independently selected compiler plan; must agree.
    definition_identity
        Exact compiled CPN definition commitment.
    execution_profile_identity
        Semantic profile retained by that plan.
    terminal_place_names
        Nonempty, ordered completion policy, never lexically resorted.
    initial_marking
        Complete starting marking, represented through the Workflow profile.
    maximum_transition_count
        Inclusive firing budget, from one through 100,000.
    """

    run_identity: identities.WorkflowRunIdentity
    closure_identity: identities.WorkflowExecutionPlanClosureIdentity
    root_identity: identities.WorkflowExecutionPlanIdentity
    plan_identity: identities.WorkflowExecutionPlanIdentity
    definition_identity: identities.WorkflowCanonicalCpnDefinitionIdentity
    execution_profile_identity: identities.WorkflowCpnExecutionProfileIdentity
    terminal_place_names: tuple[name.CpnPlaceName, ...]
    initial_marking: markings.CpnMarking
    maximum_transition_count: int
    identity: RunHeaderIdentity = dataclasses.field(init=False)
    initial_marking_sha256: str = dataclasses.field(init=False)

    def __post_init__(self) -> None:
        """Verify admission invariants before deriving either digest.

        Raises
        ------
        TypeError
            A nominal type or primitive differs from the declared schema.
        ValueError
            The root, terminal policy, bounds or marking is inconsistent.
        _fields.IncompatibleProfile
            The installed CPN semantics cannot interpret this plan.
        """
        super().__post_init__()
        if self.root_identity != self.plan_identity:
            raise ValueError("declared root differs from compiler plan")
        if self.execution_profile_identity != (
            cpn_execution_profile.WORKFLOW_CPN_EXECUTION_PROFILE_V1.identity
        ):
            raise _fields.IncompatibleProfile("unsupported execution profile")
        if not 1 <= self.maximum_transition_count <= _fields.MAX_TRANSITIONS:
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
            self, "initial_marking_sha256", hashlib.sha256(wire).hexdigest()
        )
        object.__setattr__(
            self,
            "identity",
            RunHeaderIdentity(
                value=_fields.DurableIdentity().derive(
                    domain="run-header", state=self._admission()
                )
            ),
        )

    @classmethod
    def from_plan(
        cls,
        *,
        plan: pure.WorkflowPurePlan,
        run_identity: identities.WorkflowRunIdentity,
        initial_marking: markings.CpnMarking,
        maximum_transition_count: int,
    ) -> Self:
        """Capture the compiler root without retaining deployment state.

        Parameters
        ----------
        plan
            Admitted pure plan whose definition governs the initial marking.
        run_identity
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
            run_identity=run_identity,
            closure_identity=plan.execution_plan_closure.identity,
            root_identity=plan.execution_plan_closure.root_execution_plan_identity,
            plan_identity=plan.execution_plan.identity,
            definition_identity=plan.execution_plan.compiled_cpn_definition.identity,
            execution_profile_identity=plan.execution_plan.cpn_execution_profile.identity,
            terminal_place_names=plan.terminal_place_names,
            initial_marking=initial_marking,
            maximum_transition_count=maximum_transition_count,
        )

    def _admission(self) -> _fields.State:
        """Return the semantic preimage, committing to marking bytes by hash.

        Returns
        -------
        _fields.State
            Closed fields excluding the header digest and inline document.
        """
        return {
            "contract_version": CONTRACT_VERSION,
            "run_identity": self.run_identity.value,
            "closure_identity": self.closure_identity.value,
            "root_identity": self.root_identity.value,
            "plan_identity": self.plan_identity.value,
            "definition_identity": self.definition_identity.value,
            "execution_profile_identity": self.execution_profile_identity.value,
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

    def _mapping(self) -> _fields.State:
        """Return complete typed state, preserving the exact UTF-8 document.

        Returns
        -------
        _fields.State
            Admission plus its digest and the canonical initial marking.
        """
        encoder: representation.ExperimentalWorkflowCpnMarkingEncoder = (
            representation.ExperimentalWorkflowCpnMarkingEncoder()
        )
        return {
            **self._admission(),
            "identity": self.identity.value,
            "initial_marking_json": encoder.encode(
                marking=self.initial_marking
            ).decode(encoding="utf-8"),
        }

    @classmethod
    def from_mapping(cls, values: _fields.State) -> Self:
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
        _fields.IncompatibleProfile
            The contract or a representation profile is unsupported.
        """
        fields: _fields.Fields = _fields.Fields(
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
        if fields.integer(name="contract_version") != CONTRACT_VERSION:
            raise _fields.IncompatibleProfile("unsupported durable contract")
        decoder: representation.ExperimentalWorkflowCpnMarkingDecoder = (
            representation.ExperimentalWorkflowCpnMarkingDecoder()
        )
        if (
            fields.text(name="marking_profile_identity")
            != decoder.profile_identity.value
        ):
            raise _fields.IncompatibleProfile("unsupported marking profile")
        header: Self = cls(
            run_identity=identities.WorkflowRunIdentity(
                value=fields.text(name="run_identity")
            ),
            closure_identity=identities.WorkflowExecutionPlanClosureIdentity(
                value=fields.text(name="closure_identity")
            ),
            root_identity=identities.WorkflowExecutionPlanIdentity(
                value=fields.text(name="root_identity")
            ),
            plan_identity=identities.WorkflowExecutionPlanIdentity(
                value=fields.text(name="plan_identity")
            ),
            definition_identity=identities.WorkflowCanonicalCpnDefinitionIdentity(
                value=fields.text(name="definition_identity")
            ),
            execution_profile_identity=identities.WorkflowCpnExecutionProfileIdentity(
                value=fields.text(name="execution_profile_identity")
            ),
            terminal_place_names=tuple(
                name.CpnPlaceName(value=place)
                for place in fields.strings(
                    name="terminal_place_names", maximum=_MAX_PLACES
                )
            ),
            initial_marking=decoder.decode(
                value=fields.text(name="initial_marking_json").encode(
                    encoding="utf-8"
                )
            ),
            maximum_transition_count=fields.integer(
                name="maximum_transition_count"
            ),
        )
        if (
            fields.text(name="identity") != header.identity.value
            or fields.text(name="initial_marking_sha256")
            != header.initial_marking_sha256
            or fields.text(name="initial_marking_identifier")
            != header.initial_marking.identifier.value
        ):
            raise ValueError("stored header commitment differs from admission")
        return header

"""Exercise the real checked SDK template with isolated, synthetic owners."""

from __future__ import annotations

import dataclasses
import inspect
from collections.abc import Callable
from unittest import mock

import pytest

from projectkoios.workflow.sdk import firing, identities, payloads


class SyntheticFirer(firing.Firer):
    """Record descriptor reads separately from entry into the owner hook."""

    def __init__(self, *, response: str = "success") -> None:
        """Prepare an empty-payload contract and a correlated response.

        Parameters
        ----------
        response
            Nominal outcome to supply before any deliberate result damage.
        """
        self.selected: firing.WorkflowFirerDescriptor = firing.WorkflowFirerDescriptor(
            identity=identities.WorkflowFirerIdentity(value="synthetic"),
            implementation_identity=identities.WorkflowFirerImplementationIdentity(
                value="first"
            ),
            input_contracts=(),
            output_contracts=(),
            evidence_contracts=(),
            bounds=firing.WorkflowFiringBounds(
                maximum_input_count=0,
                maximum_output_count=0,
                maximum_evidence_count=0,
                maximum_input_bytes=0,
                maximum_output_bytes=0,
                maximum_total_bytes=0,
                maximum_reason_count=1,
            ),
        )
        self.request: firing.WorkflowFiringRequest = firing.WorkflowFiringRequest(
            context=firing.WorkflowOccurrenceContext(
                definition_identity=identities.WorkflowDefinitionIdentity(
                    value="definition"
                ),
                net_instance_identity=identities.WorkflowNetInstanceIdentity(
                    value="net"
                ),
                transition_identity=identities.WorkflowTransitionIdentity(
                    value="transition"
                ),
                predecessor_marking_identity=identities.WorkflowMarkingIdentity(
                    value="marking"
                ),
                predecessor_revision=0,
                selected_binding_sha256="a" * 64,
                occurrence_identity=identities.WorkflowOccurrenceIdentity(
                    value="occurrence"
                ),
                attempt_identity=identities.WorkflowAttemptIdentity(value="attempt"),
                attempt_ordinal=0,
            ),
            binding_identity=identities.WorkflowTransitionBindingIdentity(
                value="b" * 64
            ),
            firer_identity=self.selected.identity,
            inputs=(),
        )
        self.returned: firing.WorkflowFiringResult = firing.WorkflowFiringSucceeded(
            request_identity=self.request.identity,
            occurrence_identity=self.request.context.occurrence_identity,
            attempt_identity=self.request.context.attempt_identity,
            firer_identity=self.selected.identity,
            outputs=(),
            evidence=(),
        )
        if response == "reject":
            self.returned = firing.WorkflowFiringRejected(
                request_identity=self.request.identity,
                occurrence_identity=self.request.context.occurrence_identity,
                attempt_identity=self.request.context.attempt_identity,
                firer_identity=self.request.firer_identity,
                reason_codes=("reject",),
                evidence=(),
            )
        elif response == "fail":
            self.returned = firing.WorkflowFiringFailed(
                request_identity=self.request.identity,
                occurrence_identity=self.request.context.occurrence_identity,
                attempt_identity=self.request.context.attempt_identity,
                firer_identity=self.request.firer_identity,
                failure_codes=("failed",),
                evidence=(),
            )
        self.reads: int = 0
        self.calls: list[firing.WorkflowFiringRequest] = []
        self.getter_error: BaseException | None = None
        self.hook_error: BaseException | None = None

    @property
    def descriptor(self) -> firing.WorkflowFirerDescriptor:
        """Return a separate equal record exactly once, unless faulted."""
        self.reads += 1
        if self.getter_error is not None:
            raise self.getter_error
        if self.reads > 1:
            raise AssertionError("descriptor reread")
        return dataclasses.replace(self.selected)

    def _fire(
        self, *, request: firing.WorkflowFiringRequest
    ) -> firing.WorkflowFiringResult:
        """Record entry without consulting the descriptor again.

        Parameters
        ----------
        request
            Validated template input.

        Returns
        -------
        WorkflowFiringResult
            Scripted response for subsequent SDK validation.

        Raises
        ------
        BaseException
            Only when explicitly configured by a test.
        """
        self.calls.append(request)
        if self.hook_error is not None:
            raise self.hook_error
        return self.returned

    def wrong_hook(self, *, wrong: firing.WorkflowFiringRequest) -> None:
        """Trap a hook whose keyword is not the required request.

        Parameters
        ----------
        wrong
            An incompatible keyword even if metadata advertises otherwise.
        """
        self.calls.append(wrong)


class TestFirer:
    """Require descriptor selection and distinguish the three failure stages."""

    def test__fire__missing_descriptor__cannot_bypass_selection(self) -> None:
        """Reject omission and explicit None before inspecting the deployment."""
        owner: SyntheticFirer = SyntheticFirer()
        # Exercise invalid Python calls without weakening the SDK's annotation.
        dispatch: Callable[..., firing.WorkflowFiringResult] = owner.fire
        with pytest.raises(expected_exception=TypeError, match="expected_descriptor"):
            dispatch(request=owner.request)
        with pytest.raises(expected_exception=firing.Firer.DeploymentError):
            dispatch(request=owner.request, expected_descriptor=None)
        assert owner.reads == 0 and not owner.calls

    @pytest.mark.parametrize(
        argnames="response",
        argvalues=[
            pytest.param("success", id="success"),
            pytest.param("reject", id="rejection"),
            pytest.param("fail", id="nominal-failure"),
        ],
    )
    def test__fire__valid_response__uses_one_descriptor_and_one_hook(
        self,
        *,
        response: str,
    ) -> None:
        """Return the exact checked result without another descriptor read.

        Parameters
        ----------
        response
            All three nominal outcomes with a separately constructed equal
            descriptor returned by the synthetic owner.
        """
        owner: SyntheticFirer = SyntheticFirer(response=response)
        request: firing.WorkflowFiringRequest = owner.request
        result: firing.WorkflowFiringResult = owner.fire(
            request=request, expected_descriptor=owner.selected
        )
        assert result is owner.returned
        assert owner.reads == 1 and len(owner.calls) == 1
        assert owner.calls[0] is request

    @pytest.mark.parametrize(
        argnames="response",
        argvalues=[
            pytest.param("success", id="success"),
            pytest.param("reject", id="rejection"),
            pytest.param("fail", id="nominal-failure"),
        ],
    )
    @pytest.mark.parametrize(
        argnames="damage",
        argvalues=[
            pytest.param("missing", id="missing-digest"),
            pytest.param("substitute", id="wrong-typed-digest"),
            pytest.param("foreign", id="same-bytes-wrong-digest-type"),
        ],
    )
    def test__fire__damaged_result_digest__rejects_after_invocation(
        self,
        *,
        response: str,
        damage: str,
    ) -> None:
        """Do not publish a result whose digest no longer binds its content.

        Parameters
        ----------
        response, damage
            Keep all request correlation fields intact on each nominal result.
            Alter only its derived digest after successful construction.
        """
        owner: SyntheticFirer = SyntheticFirer(response=response)
        if damage == "missing":
            object.__delattr__(owner.returned, "identity")
        elif damage == "substitute":
            object.__setattr__(
                owner.returned,
                "identity",
                identities.WorkflowFiringResultIdentity(value="f" * 64),
            )
        else:
            object.__setattr__(
                owner.returned,
                "identity",
                identities.WorkflowFiringRequestIdentity(
                    value=owner.returned.identity.value
                ),
            )
        with pytest.raises(expected_exception=firing.Firer.InvalidResultError):
            owner.fire(request=owner.request, expected_descriptor=owner.selected)
        assert owner.reads == 1 and owner.calls == [owner.request]

    @pytest.mark.parametrize(
        argnames="fault",
        argvalues=[
            pytest.param("implementation", id="same-id-different-implementation"),
            pytest.param("bounds", id="same-id-different-bounds"),
            pytest.param("order", id="same-id-reversed-evidence-contracts"),
            pytest.param("request", id="request-firer-mismatch"),
            pytest.param("reported", id="reported-descriptor-class"),
        ],
    )
    def test__fire__invalid_deployment__never_dispatches(self, *, fault: str) -> None:
        """Reject incompatible declarations and input before any hook entry.

        Parameters
        ----------
        fault
            One change to the expectation or to the original request.
        """
        owner: SyntheticFirer = SyntheticFirer()
        expected: firing.WorkflowFirerDescriptor = owner.selected
        if fault == "implementation":
            expected = dataclasses.replace(
                expected,
                implementation_identity=dataclasses.replace(
                    expected.implementation_identity, value="other"
                ),
            )
        elif fault == "bounds":
            expected = dataclasses.replace(
                expected,
                bounds=dataclasses.replace(expected.bounds, maximum_reason_count=0),
            )
        elif fault == "order":
            # No evidence is required on the response. Only a full descriptor
            # comparison can detect this ordering difference before entry.
            first: payloads.WorkflowPayloadContract = payloads.WorkflowPayloadContract(
                role="first",
                owner_identity=identities.WorkflowPayloadOwnerIdentity(value="owner"),
                payload_type_identity=identities.WorkflowPayloadTypeIdentity(
                    value="payload"
                ),
                schema_identity=identities.WorkflowPayloadSchemaIdentity(
                    value="schema"
                ),
                codec_identity=identities.WorkflowPayloadCodecIdentity(value="json"),
                representation_identity=identities.WorkflowPayloadRepresentationIdentity(
                    value="text"
                ),
                media_type="application/json",
                maximum_byte_length=8,
            )
            second: payloads.WorkflowPayloadContract = dataclasses.replace(
                first, role="second"
            )
            owner.selected = dataclasses.replace(
                expected,
                evidence_contracts=(first, second),
                bounds=dataclasses.replace(
                    expected.bounds, maximum_evidence_count=2, maximum_total_bytes=16
                ),
            )
            expected = dataclasses.replace(
                owner.selected, evidence_contracts=(second, first)
            )
        elif fault == "request":
            owner.request = dataclasses.replace(
                owner.request,
                firer_identity=identities.WorkflowFirerIdentity(value="different"),
            )
        else:
            expected = mock.Mock(spec_set=firing.WorkflowFirerDescriptor)
        with pytest.raises(expected_exception=firing.Firer.DeploymentError):
            owner.fire(request=owner.request, expected_descriptor=expected)
        assert not owner.calls

    @pytest.mark.parametrize(
        argnames="fault",
        argvalues=[
            pytest.param("getter", id="getter-claims-invocation"),
            pytest.param("getter-value", id="getter-value-error"),
            pytest.param("hook-value", id="hook-value-error"),
            pytest.param("hook", id="hook-claims-deployment"),
            pytest.param("variant", id="unsupported-return"),
            pytest.param("correlation", id="wrong-attempt"),
            pytest.param("bounds", id="too-many-codes"),
        ],
    )
    def test__fire__stage_error__classifies_by_source(self, *, fault: str) -> None:
        """Only a hook exception is invocation evidence, never its inner type.

        Parameters
        ----------
        fault
            Misleading exception or a nominal but invalid response. Observe the
            exact outer signal, redacted message and independent entry count.
        """
        owner: SyntheticFirer = SyntheticFirer()
        expected: type[Exception] = firing.Firer.InvalidResultError
        if fault in ("getter", "getter-value"):
            owner.getter_error = (
                firing.Firer.InvocationError("private detail")
                if fault == "getter"
                else ValueError("private detail")
            )
            expected = firing.Firer.DeploymentError
        elif fault in ("hook", "hook-value"):
            owner.hook_error = (
                firing.Firer.DeploymentError("private detail")
                if fault == "hook"
                else ValueError("private detail")
            )
            expected = firing.Firer.InvocationError
        elif fault == "variant":
            owner.returned = mock.Mock(spec_set=firing.WorkflowFiringSucceeded)
        elif fault == "correlation":
            assert type(owner.returned) is firing.WorkflowFiringSucceeded
            owner.returned = dataclasses.replace(
                owner.returned,
                attempt_identity=identities.WorkflowAttemptIdentity(value="other"),
            )
        else:
            owner.returned = firing.WorkflowFiringRejected(
                request_identity=owner.request.identity,
                occurrence_identity=owner.request.context.occurrence_identity,
                attempt_identity=owner.request.context.attempt_identity,
                firer_identity=owner.request.firer_identity,
                reason_codes=("first", "second"),
                evidence=(),
            )
        with pytest.raises(expected_exception=expected) as raised:
            owner.fire(request=owner.request, expected_descriptor=owner.selected)
        assert type(raised.value) is expected
        assert "private detail" not in str(object=raised.value)
        assert len(owner.calls) == int(not fault.startswith("getter"))
        assert owner.reads == 1

    @pytest.mark.parametrize(
        argnames="fault",
        argvalues=[
            pytest.param("missing", id="noncallable"),
            pytest.param("foreign", id="bound-to-another-owner"),
            pytest.param("wrapper", id="misleading-wrapped-signature"),
            pytest.param("advertised", id="fabricated-signature"),
        ],
    )
    def test__fire__incompatible_hook__fails_before_dispatch(
        self, *, fault: str
    ) -> None:
        """Check the bound callable, not just metadata copied onto a wrapper.

        Parameters
        ----------
        fault
            Replace the hook on this isolated owner only. No hook may run.
        """
        owner: SyntheticFirer = SyntheticFirer()
        other: SyntheticFirer = SyntheticFirer()
        replacement: object = None
        if fault == "foreign":
            replacement = other.fire
        elif fault in ("wrapper", "advertised"):
            attribute: str = "__wrapped__" if fault == "wrapper" else "__signature__"
            advertised: object = (
                SyntheticFirer.fire
                if fault == "wrapper"
                else inspect.signature(obj=SyntheticFirer.fire)
            )
            with (
                mock.patch.object(
                    target=SyntheticFirer.wrong_hook,
                    attribute=attribute,
                    new=advertised,
                    create=True,
                ),
                mock.patch.object(
                    target=owner, attribute="_fire", new=owner.wrong_hook
                ),
                pytest.raises(expected_exception=firing.Firer.DeploymentError),
            ):
                owner.fire(request=owner.request, expected_descriptor=owner.selected)
        if fault in ("foreign", "missing"):
            with (
                mock.patch.object(target=owner, attribute="_fire", new=replacement),
                pytest.raises(expected_exception=firing.Firer.DeploymentError),
            ):
                owner.fire(request=owner.request, expected_descriptor=owner.selected)
        assert not owner.calls and not other.calls

    def test__fire__interruption__preserves_original(self) -> None:
        """Do not turn process interruption into an owner failure."""
        owner: SyntheticFirer = SyntheticFirer()
        error: KeyboardInterrupt = KeyboardInterrupt()
        owner.hook_error = error
        with pytest.raises(expected_exception=KeyboardInterrupt) as raised:
            owner.fire(request=owner.request, expected_descriptor=owner.selected)
        assert raised.value is error
        assert owner.calls == [owner.request]

"""Verify WorkflowCpnExecutionProfile version admission in software.

These checks concern profile construction only, not installed component
behavior, execution readiness, or scientific validity.
"""

from __future__ import annotations

import dataclasses

import pytest
from projectkoios.workflow.compilation import cpn_execution_profile


class TestWorkflowCpnExecutionProfile:
    """Check that profile construction distinguishes its two version fields.

    Rebuild the immutable installed profile to hold all component choices
    fixed. Expected version strings come from the token and contract rules,
    not from the profile used for setup.
    """

    def test__constructor__semantic_version__accepts_full_token_limit(
        self,
    ) -> None:
        """Retain a 128-byte semantic version under the candidate contract.

        Replacing the two fields invokes the public constructor. A legal
        semantic token need not equal the contract or identify a deployed
        engine; both strings must survive construction unchanged.
        """
        version: str = "v:" + "a" * 126
        profile: cpn_execution_profile.WorkflowCpnExecutionProfile = (
            dataclasses.replace(
                cpn_execution_profile.WORKFLOW_CPN_EXECUTION_PROFILE_V1,
                semantic_version=version,
                contract_version="0.2.0a1",
            )
        )
        assert profile.semantic_version == version
        assert profile.contract_version == "0.2.0a1"

    @pytest.mark.parametrize(
        argnames="version",
        argvalues=[
            pytest.param("v" * 129, id="over-token-limit"),
            pytest.param("v/1", id="forbidden-separator"),
        ],
    )
    def test__constructor__semantic_version__rejects_invalid_tokens(
        self, *, version: str
    ) -> None:
        """Reject invalid profile tokens independently of component choices.

        Parameters
        ----------
        version
            A nonempty version violating the byte limit or token grammar.
            Rebuilding the profile must report this field rather than a
            component or contract error.
        """
        with pytest.raises(
            expected_exception=ValueError, match="semantic_version"
        ):
            dataclasses.replace(
                cpn_execution_profile.WORKFLOW_CPN_EXECUTION_PROFILE_V1,
                semantic_version=version,
            )

    def test__constructor__contract_version__rejects_semantic_token(
        self,
    ) -> None:
        """A legal semantic token cannot substitute for the fixed contract.

        Keep the installed components and semantic version unchanged. A
        different well-formed version must fail the contract check even
        though it would be valid in the other field.
        """
        with pytest.raises(expected_exception=ValueError, match="contract"):
            dataclasses.replace(
                cpn_execution_profile.WORKFLOW_CPN_EXECUTION_PROFILE_V1,
                contract_version="1.0.0",
            )

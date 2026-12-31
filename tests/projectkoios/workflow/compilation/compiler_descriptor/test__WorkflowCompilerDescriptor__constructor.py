"""Verify WorkflowCompilerDescriptor construction for compiler provenance.

These software checks cover field admission, not the contents of a compiler
package, the behavior of an installed compiler, or scientific validity.
"""

from __future__ import annotations

import pytest
from projectkoios.workflow.compilation import compiler_descriptor
from projectkoios.workflow.sdk.workflow import identities


class _DerivedText(str):
    """Supply valid text whose runtime type is not exactly built-in str."""


class TestWorkflowCompilerDescriptor:
    """Exercise the descriptor callers construct before compiling a plan.

    Keep unrelated inputs valid so a rejected field identifies the failed
    provenance check rather than an error in a surrounding plan.
    """

    @pytest.mark.parametrize(
        argnames="version",
        argvalues=[
            pytest.param("R", id="single-letter"),
            pytest.param("2.0_RC-1:build", id="permitted-separators"),
            pytest.param("v" * 128, id="inclusive-token-limit"),
        ],
    )
    def test__constructor__compiler_version__preserves_valid_tokens(
        self, *, version: str
    ) -> None:
        """Retain exact compiler evidence without normalizing a version.

        Parameters
        ----------
        version
            Valid ASCII token, independent of the Task/Workflow version.
            The digest spans all lowercase hexadecimal digits; it is a
            spelling example, not a claim about an installed distribution.
        """
        descriptor: compiler_descriptor.WorkflowCompilerDescriptor = (
            compiler_descriptor.WorkflowCompilerDescriptor(
                compiler_identity=identities.WorkflowCompilerIdentity(
                    value="example.compiler"
                ),
                compiler_version=version,
                compiler_distribution_sha256="0123456789abcdef" * 4,
                contract_version="0.2.0a1",
            )
        )
        assert descriptor.compiler_version == version
        assert descriptor.compiler_distribution_sha256 == "0123456789abcdef" * 4
        assert descriptor.contract_version == "0.2.0a1"

    @pytest.mark.parametrize(
        argnames=("version", "error"),
        argvalues=[
            pytest.param("", ValueError, id="empty-token"),
            pytest.param("v" * 129, ValueError, id="over-token-limit"),
            pytest.param("_rc", ValueError, id="leading-separator"),
            pytest.param("v 2", ValueError, id="embedded-space"),
            pytest.param("v1+build", ValueError, id="local-version-plus"),
            pytest.param("v\u00e9", ValueError, id="non-ascii"),
            pytest.param("v1\n", ValueError, id="trailing-newline"),
            pytest.param(
                _DerivedText(object="v1"), TypeError, id="string-subclass"
            ),
        ],
    )
    def test__constructor__compiler_version__rejects_invalid_tokens(
        self, *, version: str, error: type[TypeError | ValueError]
    ) -> None:
        """Reject invalid provenance even if a package tool accepts the text.

        Parameters
        ----------
        version
            One violation of the bounded ASCII token contract.
        error
            Wrong runtime type and malformed text are distinct failures;
            the diagnostic must name the compiler field.
        """
        with pytest.raises(expected_exception=error, match="compiler_version"):
            compiler_descriptor.WorkflowCompilerDescriptor(
                compiler_identity=identities.WorkflowCompilerIdentity(
                    value="example.compiler"
                ),
                compiler_version=version,
                compiler_distribution_sha256="a" * 64,
                contract_version="0.2.0a1",
            )

    @pytest.mark.parametrize(
        argnames=("digest", "error"),
        argvalues=[
            pytest.param("a" * 63, ValueError, id="short-digest"),
            pytest.param("a" * 65, ValueError, id="long-digest"),
            pytest.param("A" * 64, ValueError, id="uppercase-hex"),
            pytest.param("a" * 63 + "g", ValueError, id="non-hex-digit"),
            pytest.param("a" * 64 + "\n", ValueError, id="trailing-newline"),
            pytest.param(
                _DerivedText(object="a" * 64), TypeError, id="string-subclass"
            ),
        ],
    )
    def test__constructor__distribution_digest__requires_lowercase_sha256(
        self, *, digest: str, error: type[TypeError | ValueError]
    ) -> None:
        """Reject a malformed distribution digest before deriving provenance.

        Parameters
        ----------
        digest
            Synthetic deviation from exactly 64 lowercase hexadecimal digits.
        error
            Expected failure for type or spelling, attributed to the digest
            rather than the valid version fields. No artifact is read.
        """
        with pytest.raises(
            expected_exception=error, match="compiler_distribution_sha256"
        ):
            compiler_descriptor.WorkflowCompilerDescriptor(
                compiler_identity=identities.WorkflowCompilerIdentity(
                    value="example.compiler"
                ),
                compiler_version="1.0.0",
                compiler_distribution_sha256=digest,
                contract_version="0.2.0a1",
            )

    @pytest.mark.parametrize(
        argnames=("version", "error"),
        argvalues=[
            pytest.param("0.2.0a2", ValueError, id="unsupported-contract"),
            pytest.param("0.2.0a1 ", ValueError, id="padded-contract"),
            pytest.param(
                _DerivedText(object="0.2.0a1"), TypeError, id="string-subclass"
            ),
        ],
    )
    def test__constructor__contract_version__requires_exact_candidate(
        self, *, version: str, error: type[TypeError | ValueError]
    ) -> None:
        """Distinguish the fixed Task/Workflow contract from compiler tokens.

        Parameters
        ----------
        version
            An unsupported value or a non-exact string equal to the candidate.
        error
            Constructor rejection required for this value or type. A valid
            compiler version cannot authorize another contract.
        """
        with pytest.raises(expected_exception=error, match="contract"):
            compiler_descriptor.WorkflowCompilerDescriptor(
                compiler_identity=identities.WorkflowCompilerIdentity(
                    value="example.compiler"
                ),
                compiler_version="1.0.0",
                compiler_distribution_sha256="a" * 64,
                contract_version=version,
            )

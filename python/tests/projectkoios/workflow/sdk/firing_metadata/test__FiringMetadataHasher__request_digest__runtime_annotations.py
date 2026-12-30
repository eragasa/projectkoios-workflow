"""Verify runtime access to the SDK request digest signature."""

from __future__ import annotations

from typing import get_type_hints

from projectkoios.workflow.sdk import firing, firing_metadata, identities


class TestFiringMetadataHasher:
    """Check the nominal SDK types exposed to runtime consumers."""

    def test__request_digest__annotations__resolve_without_caller_globals(self) -> None:
        """Resolve the public signature without a caller-supplied namespace.

        The context must be the existing firing class, not a second record
        with the same fields. This verifies introspection, not digest bytes.
        """
        assert get_type_hints(
            obj=firing_metadata.FiringMetadataHasher.request_digest
        ) == {
            "context": firing.WorkflowOccurrenceContext,
            "binding": identities.WorkflowTransitionBindingIdentity,
            "firer": identities.WorkflowFirerIdentity,
            "inputs": tuple[firing_metadata.PayloadDigestFields, ...],
            "return": str,
        }

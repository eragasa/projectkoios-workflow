"""Software verification of TaskRequested compact request reconstruction.

Synthetic SDK metadata tests neither owner invocation nor scientific validity.
"""

from __future__ import annotations

import pytest
from projectkoios.serialization import mapping_json, typed_values
from projectkoios.workflow.execution.pure.durable import firing, payloads


class TestTaskRequested:
    """Exercise public admission of body-free, first-attempt SDK requests."""

    def _request(self) -> dict[str, typed_values.SerializableValue]:
        """Supply fresh state for each reconstruction or substitution.

        Returns
        -------
        dict
            Single-input fixture, not a compiler or scheduling assertion.
        """
        # SHA-256 of the hand-written SDK 0.2.0a1 firing-request:1 vector:
        # ordered context, binding, firer, one payload tuple for b"7", version.
        # The Task ordinal and implementation belong outside the SDK digest.
        return {
            "task_step_ordinal": 0,
            "implementation_binding_identity": (
                "projectkoios.workflow.task-implementation-binding:1:"
                + "c" * 64
            ),
            "context": {
                "definition_identity": "plan",
                "net_instance_identity": "net",
                "transition_identity": "fire",
                "predecessor_marking_identity": "mark",
                "predecessor_revision": 1,
                "selected_binding_sha256": "a" * 64,
                "occurrence_identity": "occ",
                "attempt_identity": "attempt",
                "attempt_ordinal": 0,
            },
            "binding_identity": "b" * 64,
            "firer_identity": "run",
            "inputs": (
                {
                    "role": "sample",
                    "owner_identity": "lab",
                    "payload_type_identity": "count",
                    "schema_identity": "v1",
                    "codec_identity": "raw",
                    "representation_identity": "ascii",
                    "media_type": "text/plain",
                    "byte_length": 1,
                    "payload_sha256": (
                        "7902699be42c8a8e46fbbb4501726517"
                        "e86b22c56a189f7625a6da49081b2451"
                    ),
                },
            ),
            "request_identity": (
                "ec2e6d35804ca565babf68f84f304583"
                "907867bfc327e4e8481f297df0d1a7ec"
            ),
        }

    def test__from_mapping__sdk_commitment__preserves_typed_bytes(self) -> None:
        """Recover the fixed SDK digest and exact metadata without input bytes.

        The pinned codec encodes a hand-authored mapping before any durable
        object exists. Exact byte equality covers nested tuple tags and fields,
        not availability of the original input.
        """
        codec: mapping_json.TypedJsonMappingSerializer = (
            mapping_json.TypedJsonMappingSerializer()
        )
        expected: dict[str, typed_values.SerializableValue] = self._request()
        wire: bytes = codec.serialize(record=expected)
        request: firing.TaskRequested = firing.TaskRequested.from_mapping(
            values=mapping_json.TypedJsonMappingDeserializer().deserialize(
                wire=wire
            )
        )
        assert request.request_digest.value == expected["request_identity"]
        assert type(request.inputs[0]) is payloads.PayloadMetadata
        assert codec.serialize(record=request.to_dict()) == wire

    @pytest.mark.parametrize(
        argnames=("field", "replacement"),
        argvalues=[
            pytest.param("request_identity", "0" * 64, id="forged-digest"),
            pytest.param("firer_identity", "other", id="substituted-firer"),
            pytest.param("inputs", (), id="omitted-input-metadata"),
        ],
    )
    def test__from_mapping__stale_commitment__rejects_substitution(
        self, *, field: str, replacement: str | tuple[()]
    ) -> None:
        """Require ValueError for a validly typed but unbound SDK field.

        Parameters
        ----------
        field
            Single changed component of the known request.
        replacement
            Well-formed substitute, so shape checks alone cannot suffice.
        """
        with pytest.raises(
            expected_exception=ValueError, match="request digest"
        ):
            firing.TaskRequested.from_mapping(
                values={**self._request(), field: replacement}
            )

    @pytest.mark.parametrize(
        argnames=("field", "replacement"),
        argvalues=[
            pytest.param("task_step_ordinal", False, id="boolean-zero"),
            pytest.param("inputs", [], id="list-not-typed-tuple"),
            pytest.param("context", 1, id="scalar-not-context"),
        ],
    )
    def test__from_mapping__wrong_shape__rejects_coercion(
        self,
        *,
        field: str,
        replacement: int | bool | list[typed_values.SerializableValue],
    ) -> None:
        """Require TypeError before an invalid representation becomes state.

        Parameters
        ----------
        field
            Required counter, collection or nested record.
        replacement
            Wrong typed value, including False which compares equal to zero.
        """
        with pytest.raises(expected_exception=TypeError):
            firing.TaskRequested.from_mapping(
                values={**self._request(), field: replacement}
            )

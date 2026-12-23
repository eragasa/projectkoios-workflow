# `projectkoios.workflow.execution.effectful.keys` implementation

## Responsibility

The module uses `TypedJsonMappingSerializer` for every identity preimage and
`hashlib.sha256` for digest production. Preimages include explicit private
contract-version values so incompatible pre-durability semantics cannot share
one digest namespace.

`HistoryKey.from_run`, `BindingKey.from_state`, `BindingKey.occurrence`,
`RequestCommitment.from_request`, `RequestCommitment.attempt`, and
`HistoryKey.event` are keyword-only semantic operations. They validate exact
nominal inputs, nonnegative ordinals/revisions, and bounded lexical values.

`InputWitness.from_payload` copies only role, payload identities, media type,
byte length, and digest. Its `matches_payload` operation compares those compact
fields
to a candidate bounded inline payload. Payload bytes never enter the record.

Literal independent hash preimages are maintained in
`test__runtime_key_contract.py`; tests do not call the implementation to compute
their expected digests.

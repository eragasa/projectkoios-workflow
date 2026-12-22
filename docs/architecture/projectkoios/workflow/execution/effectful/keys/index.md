# `projectkoios.workflow.execution.effectful.keys` architecture

## Responsibility

The `keys` module owns deterministic, nominal correlation values for generic
effectful execution. `HistoryKey`, `BindingKey`, `RequestCommitment`, and
`EventKey` retain lowercase SHA-256 digests. Opaque repository, authorization,
owner, and failure references retain bounded lexical values. `InputWitness`
retains payload interpretation and digest metadata without retaining payload
bytes.

Derivation belongs to the semantic value that owns the preimage. There is no
identity factory, allocator, registry, service locator, randomness source, or
clock. Occurrence derivation intentionally excludes attempts and owner state;
request commitment occurs before attempt and SDK intent construction to avoid a
cyclic identity dependency.

The module does not authorize attempts, inspect credentials, schedule CPN
bindings, or load owner records.

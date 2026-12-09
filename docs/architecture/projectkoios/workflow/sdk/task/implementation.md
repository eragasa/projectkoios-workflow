# `projectkoios.workflow.sdk.task` implementation

> **Status:** unreleased architecture candidate.

## Responsibility

The SDK subclasses the exact Mothership type:

```python
from projectkoios.tasks.base import Task as MothershipTask
```

The workspace is pinned to Mothership merge commit
`f7c21870d7557a1dc2a0c17f9ae3d9c2135ddfd2`. It retains reviewed typed-record
revision `f8309738d3c74f3c88602065bc153d8844dc274f` as an ancestor and supplies
cooperative `BaseTypedRecord` field validation, public `from_mapping()`, and the
current canonical Mothership source layout. [`WF-ISSUE-0019`](../../issues/WF-ISSUE-0019.md)
remains open for dependency-artifact designation and external adoption evidence.

All state-bearing records use `projectkoios.serialization.records.BaseTypedRecord` with explicit `_mapping()` and public `from_mapping()` implementations. Owner `__post_init__()` methods call `super().__post_init__()` once before enforcing correlated invariants or deriving identity. Project Koios serialization exclusively owns typed JSON. Content identities hash one standard canonical serialization boundary; the SDK must not add private serializers or preimage frameworks.

Concrete records validate themselves in chained `__post_init__` methods. Closed fields use exact concrete-type checks. Child Task membership uses `isinstance(value, Task)`. Validation remains explicit and nominal, with no reflection framework, metaclass registry, arbitrary callable discovery, or runtime signature inspection.

Boundary declarations are static. They contain no supplied values, invocations, child connections, runtime outcomes, or live methods. Task identity includes boundary identities; boundary identities exclude Task identity. Unit success uses an explicit terminal success port. Pure and effectful route declarations remain distinct and do not imply a shared in-flight lifecycle.

Composition validation requires references to resolve, every child entry to be bound once, export targets to be unique, and ordering to be canonical. Direct port connections use exact equality: control-to-control, or equal payload contracts with equal CPN color names and definitions. No conversion or subtype relation is inferred. Differing endpoints require an explicit adapter Task.

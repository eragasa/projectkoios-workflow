# `TaskMethodHost` implementation

## Responsibility

`TaskMethodHost` is an `ABC` whose public `prepare` and `start` methods are final.
Subclasses provide exact `implementation_binding` and `owner_record_loader`
properties plus `_prepare` and `_start` hooks.

Before preparation, the final method validates intent type, authorization
reference, hosted binding type, loader nominality, and intent-binding content
identity. It then requires exact intent readback.

Before possible owner entry, `start` repeats hosted binding and loader checks and
rejects a retained intent for another binding. Only then may `_start` run. The
returned SDK outcome is revalidated through the existing pure correlation
validator; Workflow does not replace owner classification or evidence.

The focused host test proves a foreign binding leaves the `_start` invocation
count at zero.

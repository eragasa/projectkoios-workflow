# `TaskMethodHost` implementation

## Responsibility

`TaskMethodHost` is an `ABC` whose public `prepare` and `start` methods are final.
Subclasses provide exact `implementation_binding` and `owner_record_loader`
properties plus `_prepare` and `_start` hooks.

Before preparation, the final method validates intent type, authorization
reference, hosted binding type, loader nominality, and intent-binding content
identity. It then requires a nominal `TaskMethodPreparationResult` whose retained
intent exactly equals the request. The owner adapter, not Workflow, derives the
closed disposition from durable owner evidence.

Before possible owner entry, `start` repeats hosted binding and loader checks and
rejects a retained intent for another binding. Only then may `_start` run. The
returned SDK outcome is revalidated through the existing pure correlation
validator; Workflow does not replace owner classification, owner authority, or
evidence. The engine's application authorization fence is separate and does not
weaken this owner entry-time boundary.

# `OwnerRecordLoader` implementation

## Responsibility

`OwnerRecordLoader` is an `ABC` with final `load_intent` and `load_outcome` template
methods. Concrete owners implement `_load_intent` and `_load_outcome`; public
method replacement is rejected.

Each final method validates the exact `OwnerReference`, requires the exact
retained record type, and checks that the returned reference equals the
requested value. The interface exposes no reconcile, cancel, repair, prepare,
or start operation.

Test doubles verify exact readback without performing owner I/O.

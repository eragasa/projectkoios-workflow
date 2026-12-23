# `RunHistory` implementation

## Responsibility

`RunHistory` is a frozen, slotted, keyword-only `BaseTypedRecord`. Construction
requires a nonempty bounded event tuple and the current private history contract
version. `_validate_chain` verifies stream key, zero-based sequence, and exact
predecessor keys. `_validate_semantics` performs the pure event fold.

The fold recomputes history, occurrence, and attempt identities from retained
preimages. It advances marking state only for routing or linked successful
commits, rejects post-limit work, and requires settlement to match the exact
reconstructed state. The implementation contains no repository call, scheduler,
CPN firer, or owner port invocation.

`test__RunHistory.py` supplies valid streams and independent corruptions for
identity, ordering, exact-limit, and occurrence-reuse behavior.

# `RunHistory` architecture

## Responsibility

`RunHistory` is the immutable generic authority for one complete retained
history prefix. It owns stream/repository correlation, predecessor linkage,
contiguous sequence, occurrence and attempt ordering, compact owner-record
linkage, successful CPN advancement evidence, transition counts, and terminal
settlement consistency.

It does not own storage atomicity, scheduling, CPN firing, owner invocation,
owner classification, reconciliation, or payload evidence. Its validation fold
accepts only retained records and produces no external effect.

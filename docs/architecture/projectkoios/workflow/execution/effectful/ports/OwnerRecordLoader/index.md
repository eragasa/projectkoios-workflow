# `OwnerRecordLoader` architecture

## Responsibility

`OwnerRecordLoader` is the nominal side-effect-free boundary for reading one
exact owner-retained intent or outcome by opaque reference. It exists so
restart and
replay can obtain already retained records without invoking, reconciling,
repairing, cancelling, or redispatching an owner operation.

Workflow validates only exact reference readback and record correlation. The
owner remains authoritative for journal structure, evidence bodies,
classification, and query semantics.

# `projectkoios.workflow.compilation.planning` implementation

## Responsibility

The compiler returns one complete plan closure or raises a closed validation
error. It never returns a plan with unresolved method implementations, fragment
names, connections, exports, child-plan references, or CPN structure.

Plan identities hash canonical `projectkoios.serialization` mappings. A plan
retains the compiled `CpnDefinition`, exact Task and method-boundary identities,
occurrence paths, selected pure firer and manifest records, retained payload
bindings, the execution profile, and compiler evidence. Parent plans retain
exact child-plan references rather than embedded child graphs. Deployment and
worker-environment linking remain separate records.

Compilation rejects direct or indirect Workflow cycles, unsupported effectful
methods, incomplete or extra pure selections, invalid flattened CPNs, incompatible
firer contracts, and composition that cannot resolve against the authored Task
graph.

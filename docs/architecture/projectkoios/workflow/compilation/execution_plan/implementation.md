# `projectkoios.workflow.compilation.execution_plan` implementation

## Responsibility

The source modules separate compiler operation, compiler inputs, provenance, plan components, plan artifacts, and deployment linkage:

- `workflow_compiler.py` owns `WorkflowCompiler.compile()`;
- `implementation_selections.py` owns post-authoring compiler selections;
- `compiler_descriptor.py` owns compiler provenance;
- `cpn_execution_profile.py` owns the closed CPN semantic profile;
- `execution_plan_bindings.py` owns semantic plan components;
- `execution_plan.py` owns compiled CPN, plan, and closure records; and
- `deployment_bindings.py` owns optional Workflow-controlled deployment linkage.

`WorkflowCompiler.compile()` returns one complete plan closure or raises a closed validation error. It never returns a plan with unresolved route kinds, implementation selections, fragment names, connections, exports, child-plan references, or CPN structure.

Compilation accepts two independently validated, canonically ordered selection
inventories: pure firer selections and effectful-method implementation
selections. For each reachable non-opaque method boundary it branches on
`TaskMethodRouteKind` before consulting either inventory. Exact coverage means:

- every `PURE` boundary appears once in the pure inventory and never in the
  effectful inventory;
- every `EFFECTFUL` boundary appears once in the effectful inventory and never
  in the pure inventory; and
- neither inventory contains an extra, duplicate, substituted, or unreachable
  selection.

Pure compatibility validates ordered arguments, success result, evidence
limits, and frozen `Firer` bounds. Effectful compatibility validates ordered
arguments, zero-or-one success result, every declared error code and payload,
evidence limits, implementation bounds, and contract version. Both routes use
exact payload owner, type, schema, codec, representation, media type, and byte-
bound compatibility.

An effectful plan binding is an immutable semantic record. Its owning record
derives a canonical content-identity string from standard
`projectkoios.serialization` output; Workflow does not add one-field identity
classes for operation names, implementation names, occurrences, attempts, or
new content hashes. Runtime identifiers remain validated fields on the records
that own their correlation semantics.

Plan identity includes the ordered content identities of both pure and effectful
bindings. Changing an effectful operation selection, implementation revision,
manifest, method boundary, task path, or transition association therefore
changes the plan identity. Deployment location, worker process, scheduling, and
host authority remain outside the semantic plan.

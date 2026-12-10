# `projectkoios.workflow.compilation.bindings` implementation

## Responsibility

Represent Workflow-controlled deployment linkage as frozen records. Retain
exact pure manifest, firer implementation, deployment, and worker-environment
values plus exact child-plan deployment references. Keep live implementations
and process-local resources outside retained artifacts.

Do not add effectful hosts to this artifact. An effectful plan binding supplies
the immutable semantic information needed to construct an intent; transfer,
execution, persistence, scheduling, authority, reconciliation transport, and
operational recovery belong to the consuming host.

Enforce complete ordered coverage of pure and child bindings, exact plan
identity, semantic implementation preservation, and child-plan closure. Never
accept identity-only agreement when complete descriptor content differs.
Provider-specific resources remain owner-controlled and absent from generic
Workflow bindings.

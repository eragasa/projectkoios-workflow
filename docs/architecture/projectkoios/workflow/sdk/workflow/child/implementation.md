# `projectkoios.workflow.sdk.workflow.child` implementation

## Responsibility

Implement the child Workflow boundary beneath `projectkoios.workflow.sdk.workflow.child` using documentation-only package initializers and direct semantic leaf imports. The package must not retain a `child_run` alias or aggregate export surface.

Creation contracts close over parent run identity, parent Task occurrence identity, exact child `Workflow` content identity, exact child execution-plan target, child subject identity, admitted constructor/method argument bindings, declared payload-valued method exits, creator authority, creator implementation identity, deployment binding, and contract version. Each admission names the exact constructor or method boundary identity plus its port name. The source `Workflow` is an `InitVar` used to validate the command and is not retained as runtime state. Observation contracts close over the expected Workflow content identity, exact plan identity, registry source, and snapshot identities and distinguish absent, exact-existing, conflict, indeterminate, and error outcomes without Boolean collapse.

Runtime relation identity binds the accepted creation request to the actual child run. Persistence and creator coordination must be idempotent and conflict-detecting. A repeated equivalent request returns the retained relation; a conflicting observation is preserved as explicit evidence rather than overwritten.

Terminal delivery must retain the child outcome before the parent admits it. Replay consumes the retained delivery and never recreates the child run or repeats a completed external effect. Service clients, repositories, callables, SNAKES nets, mutable payload values, and source Workflow objects are forbidden from retained SDK record state.

Child-run identities hash standard canonical typed mappings through `projectkoios.serialization`. There is no private identity-preimage schema, legacy definition wrapper, or parallel serialization framework.

Memory reclamation remains deferred. Child-run relations, pending creation, retained observation, terminal delivery, and replay evidence are durable reachability roots until a separately accepted retention policy permits compaction.

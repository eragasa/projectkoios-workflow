# `projectkoios.workflow.sdk` implementation

## Responsibility

Build the SDK as a separately installable distribution from the `python/`
apartment. Production modules live under
`python/src/projectkoios/workflow/sdk/`, and source-mirrored tests live under
`python/tests/projectkoios/workflow/sdk/`. The service
distribution depends inward on the SDK; the SDK never imports Workflow service,
persistence, compiler, CPN implementation, or owner packages.

The SDK depends on Mothership distribution `projectkoios` for the canonical
`projectkoios.tasks.base.Task` root and the shared typed-record and canonical
JSON implementation. SDK Task types subclass that nominal Task root rather than
copying its semantic fields into an unrelated model. SDK records supply explicit
mappings and domain validation; `projectkoios.serialization` supplies
normalization, typed values, JSON mechanics, and record round trips. Do not
create an SDK-local reflection framework, metaclass-based discovery mechanism,
serializer registry, or parallel generic serialization hierarchy.

`Firer.fire()` is a concrete non-overridable validating template method, and
consumer integrations implement `_fire()`. It represents one pure Task
invocation. Prepare, stage, start, observe, reconcile, cancel, collect, claims,
leases, and effects remain excluded from that pure route. Effectful operations
must never be routed through `Firer`.

The Task/Workflow candidate adds nominal immutable source definitions, bounded
Task-level CPN fragment contracts, canonical callable boundaries, and child
Workflow boundary records. The authoring hierarchy is
`projectkoios.tasks.base.Task` → SDK `Task` → SDK `Workflow`. Ordinary SDK
`Task` values are concrete and need no leaf marker subtype.
Constructors bind Task entry ports and declared methods return immutable exit
references; neither surface executes the source object. Task execution remains
separate through pure firing, a durable effect lifecycle, or a child Workflow
run service.

Public records are frozen and slotted, reject unbounded domain data, carry
explicit contract versions, and reconstruct nested nominal types explicitly.
Nominal ABCs enforce runtime membership; static generic parameters cannot
replace runtime validation. ABCs have no hidden discovery, storage, authority,
or execution behavior. Runtime records contain bounded typed values or immutable
payload references and never persist live Task, CPN-engine, SNAKES, provider, or
repository objects. Durable garbage collection and retention mechanisms are
deferred, but this memory boundary is mandatory now.

Owner adoption begins through outward adapters and an exact immutable
SDK–Mothership artifact statement. Source visibility, a mutable checkout, or a Git
revision alone is insufficient adoption evidence.

Reusable bases may calculate content identities, validate inheritance, enforce
request/result types, and construct closed outcomes. They must not implement
scientific policy, mint authority, launch executables, retry effects, create
child Workflow runs, or mutate CPN state.

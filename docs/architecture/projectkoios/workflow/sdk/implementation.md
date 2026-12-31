# `projectkoios.workflow.sdk` implementation

## Responsibility

Build the SDK as a separately installable distribution from the `python/`
apartment. The SDK depends on Mothership for `projectkoios.tasks.base.Task`,
`BaseTypedRecord`, typed values, and canonical JSON. It does not copy Task
semantics or create a parallel serialization, schema, registry, or reflection
framework.

`TaskMethodRouteKind` is the first closed execution classification on each
method boundary. Compiler and runtime code branch exhaustively on `PURE` and
`EFFECTFUL`; unknown values and cross-kind implementation substitutions fail
closed.

`Firer.fire()` remains the validating non-overridable template for pure methods.
Effectful methods never use `Firer`. They use immutable descriptors,
post-authoring selections, intents, outcomes, and deterministic admission/replay
functions. These values describe and correlate an effect but never execute,
persist, schedule, authorize, retry, cancel, or reconcile it by themselves.

`sdk.bound_methods.SynchronousMethodValidator` checks whether an already
captured Python method is bound to the selected receiver and accepts a specific
set of keywords synchronously. It does not discover or invoke implementations.
`Firer.fire()` and durable Task deployment each retain nominal admission,
selection, and failure classification. Both dispatch the same methods they
checked. The validator is not re-exported from the SDK root.

Durable execution requires this SDK capability only for live Task deployment.
An older SDK without it cannot validate a new Task deployment; the executor
returns `DEPLOYMENT` rather than dispatching unchecked. Owner-free replay and
observation of settled runs do not require the validator.

Concrete records validate in chained `__post_init__` methods and reconstruct
wire values explicitly in public `from_mapping`. Concrete `__post_init__`
methods call `super().__post_init__()` before owner invariants. Closed fields use exact concrete
type checks; Task hierarchy membership uses `isinstance(value, Task)`. Public
records are frozen and slotted, bounded, explicitly versioned, and contain no
live Task, CPN engine, provider, repository, process, credential, callable, or
private owner locator.

The effectful model uses ordinary validated fields for operation names,
implementation revisions, runtime occurrence identifiers, attempt ordinals, and
derived content-identity strings. A small nominal class is added only when a
value has independently reusable behavior that cannot be enforced by its owning
record. The architecture does not create miniature wrappers merely to make
same-shaped strings nominally different.

Workflow owns reusable declarations, plan inputs, immutable correlation records,
and deterministic state transitions. Owner repositories retain their domain
atomicity and effect implementation. A host retains execution, storage,
scheduling, authority, and operational recovery. Passing SDK tests is software
verification only and does not designate an artifact, authorize an effect, or
claim owner adoption.

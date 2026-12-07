# `AbstractTask` implementation

## Responsibility

Use a nominal ABC with non-overridable execution-role construction and explicit subclass validation. Reject a subclass that supplies both atomic route state and Workflow composition, inherits conflicting route declarations, replaces the validated definition template method, or attempts to restate Mothership Task semantic fields.

Atomic execution-role definitions retain bounded identities, exact external Task references where applicable, and exact route descriptors.
Pure routes name an SDK firer descriptor; effectful routes name a separately
accepted lifecycle descriptor. Neither retains a live implementation. Provider specialization remains owner-controlled: QE and VASP may derive different owner records from one common execution role without adding backend fields or Task-domain semantics to this Workflow source contract.

Workflow specialization is defined by `AbstractWorkflow`; nesting creates a
separate child Workflow run at runtime. Tests must cover nominal membership, final-method
enforcement, immutable-definition stability, ambiguous route rejection, live
object exclusion, and owner mutation after definition construction.

# `projectkoios.workflow.sdk.lifecycle` implementation

> **Status:** bounded unreleased candidate implementation. This evidence does not
> designate an artifact, authorize host execution, or establish adoption.

## Responsibility

The effectful branch selected by `TaskMethodRouteKind.EFFECTFUL` is represented
by frozen, slotted, bounded typed records and deterministic validation
functions. Descriptor and manifest records live in
`projectkoios.workflow.sdk.task.effectful`; intent, outcome, admission, and
replay values live in `projectkoios.workflow.sdk.lifecycle.effectful`. Concrete
records call `super().__post_init__()` for Mothership-owned field validation and
implement public `from_mapping()` decoders. They do not introduce a private
serializer, registry, reflection system, executable provider object, or generic
identity hierarchy.

The minimum record set is:

- `EffectfulTaskMethodImplementationDescriptor`, containing an operation name,
  exact implementation revision name, ordered input contract, zero-or-one
  success contract, closed error contracts, bounded evidence contracts, resource
  bounds, and contract version;
- `EffectfulTaskMethodImplementationSelection`, binding one exact
  `TaskContentIdentity` and `TaskMethodBoundaryIdentity` to one descriptor and
  immutable owner manifest after authoring;
- `EffectfulTaskMethodIntent`, retaining one exact compiled binding content
  identity, runtime occurrence identifier, attempt ordinal, admitted inputs,
  and a derived content identity;
- `EffectfulTaskMethodOutcome`, retaining exact intent correlation, admitted
  evidence, outcome-specific payloads, and a derived content identity; and
- deterministic admission and replay functions that validate correlation and
  determine whether a retained outcome may supply the declared CPN result.

The outcome record begins with a second closed enum:

```text
EffectfulTaskMethodOutcomeKind
├── REJECTED_BEFORE_EFFECT
├── KNOWN_NOT_APPLIED
├── SUCCEEDED
├── FAILED_AFTER_APPLY
└── AMBIGUOUS
```

`REJECTED_BEFORE_EFFECT` proves the effect boundary was not entered.
`KNOWN_NOT_APPLIED` is an authoritative post-intent observation that no effect
occurred. `SUCCEEDED` supplies the declared success payload. `FAILED_AFTER_APPLY`
retains a declared failure after an effect or partial effect is known to have
occurred. `AMBIGUOUS` means Workflow cannot establish whether the effect
occurred and therefore cannot authorize automatic redispatch.

Completed outcomes are replayed from retained immutable values and never cause
host reinvocation. A new attempt requires a new caller-supplied runtime attempt
identifier and explicit host policy; the SDK does not mint authority or decide
retry. An ambiguous outcome blocks automatic creation of a replacement attempt
until owner or host reconciliation supplies a later authoritative observation.

Descriptors and plan bindings contain no callable, filesystem path, executable,
credential, repository, scheduler, or provider handle. Operation and
implementation names are selected after Task authoring and therefore do not
contribute to immutable Task authoring identity. The compiler binds them to the
exact method boundary, Task content identity, parent-local task path, and CPN
transition.

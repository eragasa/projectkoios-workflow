# `projectkoios.workflow.sdk` architecture

> **Status:** unreleased `0.2.0a1` candidate. No artifact, external adoption,
> release, effect execution, or deployment is authorized by this document.

## Responsibility

The SDK is the candidate stable library surface for immutable Workflow
contracts. It owns frozen slotted records, nominal runtime-enforced interfaces
where interchangeability requires them, bounded codecs, Task-level CPN
authoring values, method-route classification, pure firing contracts, effectful
intent/outcome contracts, and child Workflow boundary records.

The SDK Task is a nominal subclass of `projectkoios.tasks.base.Task` and adds one
bounded `CpnFragment`, constructor boundary, method boundaries, parent-local
child Task mapping, explicit connections, and exports. `Workflow` is the only
SDK Task specialization and denotes a separately compiled boundary.

Every Task method begins with the closed `TaskMethodRouteKind` enum:

- `PURE` selects a deterministic `Firer` implementation;
- `EFFECTFUL` selects immutable effectful-method descriptor, intent, and outcome
  contracts; and
- child `Workflow` execution remains a separate compiled boundary, not another
  enum value.

The SDK contains no generic `Action` or `ExternalAction` hierarchy. It also
contains no scheduler, database, worker service, dispatch loop, authority
issuer, owner implementation, effect executor, mutable marking store, or domain
payload repository. Hosts may consume SDK intent/outcome records, but host
execution and storage remain outside Workflow library responsibility.

Operation names, implementation revision names, runtime occurrence identifiers,
attempt identifiers, and new content hashes are validated by their owning
records. The effectful contract does not add a family of one-field identity
classes or imply a generic `Identity` base class.

## Packaging baseline

The SDK is built from `python/`, imports Mothership Task and serialization
contracts directly, and uses documentation-only package initializers with
semantic leaf imports. The development source remains pinned to Mothership
semantic-document revision `8e1ea2da3d6b3454129d4a5778f125c7cf0aa810`,
merged by PR #19 as `6f4643a4582285f4d8442831757316b9e42f5f39`.
It retains the reviewed Task and typed-record foundations while selecting the
`projectkoios==0.2.0` compatibility boundary; this is development evidence,
not a designated package-index artifact or adoption statement.

Related architecture is under [`task/`](task/), [`cpn/`](cpn/),
[`workflow/`](workflow/), pure [`actions/`](actions/), and effectful
[`lifecycle/`](lifecycle/). Compilation and plan closure remain service-library
internals under [`../compilation/`](../compilation/).

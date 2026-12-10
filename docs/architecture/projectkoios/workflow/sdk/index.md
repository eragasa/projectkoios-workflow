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
semantic leaf imports. The development source remains pinned to Mothership `main` revision
`e04fd9a715f3cd8546186fec7fb07bbda41238b1`, merged by PR #21. It retains
the reviewed Task, typed-record, and semantic-document APIs while selecting the
`projectkoios==0.2.1` compatibility boundary and additively supplies the
repository Task semantic-transcript projection. Workflow does not treat that
projection as execution authority. This is development evidence, not a
designated package-index artifact or adoption statement.

Related architecture is under [`task/`](task/), [`cpn/`](cpn/),
[`workflow/`](workflow/), pure [`actions/`](actions/), and effectful
[`lifecycle/`](lifecycle/). Compilation and plan closure remain service-library
internals under [`../compilation/`](../compilation/).

# WF-ISSUE-0019 — Mothership Task subclass dependency artifact

- **Kind:** dependency
- **Status:** NARROWED
- **Workflow-local scope:** SDK Task nominal inheritance and canonical serialization
- **Authoritative owner:** Mothership `projectkoios`

## Problem or question

Which exact immutable Mothership source revision supplies the `projectkoios.tasks.base.Task`, cooperative `BaseTypedRecord`, and public reconstruction boundaries required by the Workflow SDK `Task` and `Workflow` specialization?

## Current evidence

The prior Workflow workspace source pin, `eef4c16a32b8e2acc2ffef8724ea81cad4566c03`, contained `projectkoios.tasks` document support but no `projectkoios.tasks.base` module. With explicit operator authorization, the development workspace, SDK workspace, lockfile, and CI source-install check were repinned to Mothership commit `95d44ffaa8cb03700120c92b395cbc2bc8e6367e`, tree `17cf61198ac17b560fd68f3978132f7b1720ddf3`, which retains the frozen slotted `projectkoios.tasks.base.Task` foundation, moves Mothership Python sources/tests to `python/src` and `python/test`, and supplies the owner-controlled `projectkoios.json_schema` model-first DataObject JSON Schema generation contract without a legacy alias.

A later owner-authorized repin moved both Workflow workspaces and the lockfile to Mothership commit `f8309738d3c74f3c88602065bc153d8844dc274f`. That revision retains the Task and schema foundations and adds cooperative `BaseTypedRecord.__post_init__()` validation, public `from_mapping()`, exact bytes and concrete-dataclass support, and closed PEP 695 type-alias handling. Workflow migrated every concrete typed record to call the base validator and expose the public mapping constructor.

Mothership PR #18 subsequently merged current `main` into its feature branch without rebasing. The owner-designated dependency head is now merge commit `f7c21870d7557a1dc2a0c17f9ae3d9c2135ddfd2`, tree `90db3635643965a1522da3279ec2fbbca4af03d7`. It retains `f8309738d3c74f3c88602065bc153d8844dc274f` as its first parent and ports the named-document-link-root capability from current `main` into the canonical Python source layout.

`uv lock` and `uv sync --all-extras` fetched and built the exact `f7c21870` Git source successfully. Full SDK and service tests, static checks, builds, and an isolated wheel installation passed against that exact revision. This also demonstrated a frozen slotted concrete SDK Task subclass, a `Workflow` specialization, canonical typed-JSON round trip, inherited Mothership validation, nominal membership, and explicit pickle rejection.

Mothership PR #19 then established the `projectkoios==0.2.0` semantic-document compatibility boundary. Workflow pinned its exact feature revision `8e1ea2da3d6b3454129d4a5778f125c7cf0aa810`, merged by PR #19 as `6f4643a4582285f4d8442831757316b9e42f5f39`. That source retained the Task and typed-record foundations used by Workflow while adding the canonical `projectkoios.docs.semantic` replacement.

Mothership PR #20 subsequently established the human-authorized compatible patch boundary `projectkoios==0.2.1` without a callable, record, schema, renderer, or wire-profile change. Workflow pinned exact validated revision `3ed348bb2dfd06ed5795ee2da836844007410035`, merged as `19c342457e419f54ae9f4a0b639c587ee4a90549`.

Mothership PR #21 then additively introduced repository Task semantic-transcript composition without changing the `projectkoios==0.2.1` version or the Task, typed-record, serialization, or semantic-document contracts consumed by Workflow. Workflow then pinned `main` revision `e04fd9a715f3cd8546186fec7fb07bbda41238b1`, tree `b3b590181fdd34a31b886877887880263e58d316`. The repository-console projection remains outside Workflow execution authority.

The workspace, SDK, shared lockfile, and isolated wheel check now select Mothership revision `44c809723a1e073970b9698a4d998e9c62901f6a`, tree `430c31529f6c84d4ba468c8bfabbc10f45b2c996`. The distribution requirement remains `projectkoios==0.2.1`.

This proves development-source compatibility only. The Git source pin is not a designated SDK dependency artifact, Mothership release, or external-owner adoption statement. Workflow does not own Mothership versioning, tagging, release, or artifact policy.

## Consequence

The exact owner-supplied Mothership source dependency is no longer a Workflow integration blocker. The SDK and service can reproduce the nominal Task hierarchy, cooperative typed-record validation, canonical serialization, and public reconstruction boundary from `44c809723a1e073970b9698a4d998e9c62901f6a` without a duplicate root or compatibility shim.

This source integration does not create a Mothership version, tag, package-index release, or external-owner adoption statement. Those remain under Mothership and consuming-owner authority.

## Alternatives and recommendation

Retain the exact immutable Git revision for the unreleased Workflow candidate. Do not prescribe a Mothership version or tag, copy the Task implementation into Workflow, or claim external adoption. If a package-index artifact later replaces the source pin, repeat subclass, serialization, no-pickle, sdist, wheel, and isolated-install validation against that owner-designated artifact.

Composition rather than inheritance remains an architecture fallback only if the Mothership owner rejects subclassing or the supplied nominal type cannot satisfy the reviewed immutable serialization boundary. Selecting that fallback requires a separate architecture decision rather than an implementation convenience.

## Resolution gate

The source-integration portion is satisfied: Workflow records and locks exact Mothership revision `44c809723a1e073970b9698a4d998e9c62901f6a` while retaining the `projectkoios==0.2.1` dependency boundary. It installs the Mothership and Workflow wheels in isolation and verifies the reviewed subclass, serialization, and additive repository-console import invariants. The record remains narrowed rather than claiming a package-index release or external adoption. A later dependency form change requires the same isolated integration checks against the newly owner-designated artifact.

## Affected architecture

The SDK package architecture under [`../sdk/task/`](../sdk/task/), concrete `Task` under [`../sdk/task/Task/`](../sdk/task/Task/), `Workflow` under [`../sdk/workflow/Workflow/`](../sdk/workflow/Workflow/), SDK serialization, distribution provenance, and the broader adoption gate are affected.

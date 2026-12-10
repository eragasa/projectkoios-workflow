# projectkoios-workflow-sdk

Consumer integration SDK candidate for the Project Koios CPN workflow platform.

The unreleased `0.2.0a1` candidate uses Mothership's actual
`projectkoios.serialization` implementation for SDK typed records and canonical
JSON. The pure-firing identities, payloads, requests, results, descriptors, and
integration manifests inherit `BaseTypedRecord`; SDK codecs are bounded adapters
over those records. The former `0.1.0a1` bytes are retained only as historical
comparison evidence and are not a compatibility promise.

The distribution depends on Mothership distribution `projectkoios==0.2.1`.
This repository's workspace and SDK `uv` source select immutable Mothership
compatibility revision `3ed348bb2dfd06ed5795ee2da836844007410035`,
merged by Mothership PR #20 as `19c342457e419f54ae9f4a0b639c587ee4a90549`.
That revision retains the reviewed Task, typed-record, and canonical
`projectkoios.docs.semantic` APIs without a callable or wire-contract change. An external artifact
gate must bind the SDK wheel to the exact Mothership artifact used to satisfy
that dependency. Wheel metadata alone cannot prove the Git source.

The distribution is rooted in the repository's `python/` apartment. Its
production package is source-mirrored by tests:

- `python/src/projectkoios/workflow/sdk/`;
- `python/tests/projectkoios/workflow/sdk/`.

Shared pytest configuration in `python/tests/conftest.py` supplies configured
source and test roots; repository-aware tests do not infer them from
`__file__` parent counts.

The same unreleased candidate also carries separately gated Task/Workflow
records: immutable Task and Workflow definitions, deterministic compiler/link
identities, admitted-input and export records, child-run create/observe DTOs,
and nominal creator/observer validation ABCs. Those modules already delegate
canonical mapping serialization to `projectkoios.serialization`. They do not
invoke an owner, create or observe a child run, issue authority, resolve
payloads, or add orchestration or persistence.

Model-originated intent remains untrusted declarative data. The SDK accepts no
model-supplied code, callbacks, imports, expressions, paths, registries,
resources, credentials, or deployment authority.

## Candidate use

### Child-run candidate guide

The [child-run candidate guide](docs/child_run_candidate.md) contains executable
conformance evidence for **unreleased candidate direct imports**. It is not a
supported public API or production integration recommendation and does not
authorize owner adoption. Candidate package initializers do not aggregate or
re-export leaf symbols.

Every candidate surface may change or be removed before promotion or release.
The package provides no scheduler, worker daemon, effect lifecycle, registry
database, persistence, authority issuance, artifact resolution, or production
compatibility promise.

This package is for local integration development and conformance evidence only.
It must not be used for production execution, external effects, credential or
authority transfer, private payload transfer, or as a substitute for
authoritative CPN marking and occurrence history.

The authoritative architecture and gate evidence live under
`docs/architecture/projectkoios/workflow/sdk/` and
`docs/tasks/integrations/` in the parent repository.

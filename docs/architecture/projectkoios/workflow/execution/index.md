# `projectkoios.workflow.execution` architecture

## Responsibility

`projectkoios.workflow.execution` owns Workflow-library execution semantics over
compiler-produced plans and canonical CPN state. It separates pure execution
from the effectful execution foundation rather than combining both routes in a
single service object or second scheduler.

The existing `pure` package owns pure-only scheduling, firing, replay, and
composite execution. The `effectful` package owns deterministic effectful keys,
generic append-only history validation using inherited Mothership
serialization, and nominal ports. A
CPN marking remains the sole source of scheduling truth; this package does not
introduce a queue, fired-transition set, lease, or worker fleet.

## Owned concepts

- pure plan execution and replay boundaries;
- deterministic effectful occurrence and attempt correlation;
- generic Workflow history semantics;
- validation of owner-retained intent and outcome correlation; and
- execution-facing nominal ports whose concrete adapters are owned elsewhere.

## Exclusions

This boundary does not own operation payload semantics, credentials, provider
clients, application deployment, owner journals, concrete effectful-history
storage, or authority issuance. Effect invocation remains behind an
owner-controlled host and requires a separately authorized later checkpoint.

See [schematics](schematics.md), [implementation](implementation.md), and the
[effectful execution architecture](effectful/index.md).

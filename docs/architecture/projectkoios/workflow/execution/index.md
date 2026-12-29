# `projectkoios.workflow.execution` architecture

## Responsibility

`projectkoios.workflow.execution` owns Workflow-library execution semantics over
compiler-produced plans and canonical CPN state. It separates pure execution
from the effectful execution boundary rather than combining route-specific run
engines.

The existing `pure` package owns pure-only plan, scheduling, firing, and replay.
The `effectful` package owns deterministic keys, generic history validation,
exact effectful-only plan admission, scheduling classification, pure retained
replay, and a bounded one-transition engine behind nominal ports. Both route
wrappers delegate canonical enablement and selection to the single private
`_scheduling` kernel. A CPN marking remains the sole scheduling truth; no queue,
fired-transition set, lease, or worker fleet is introduced.

## Owned concepts

- pure plan execution and replay boundaries;
- one private canonical CPN scheduling observation kernel;
- exact effectful-only compiler-plan admission and route classification;
- deterministic effectful occurrence and attempt correlation;
- generic Workflow history semantics;
- validation of owner-retained records and complete outcome-event admission;
- execution-facing nominal ports whose concrete adapters are owned elsewhere;
- deterministic effectful retained replay without owner invocation; and
- public host start only after direct intent-link append, pristine owner
  preparation, and fresh, exactly correlated application authorization.

## Exclusions

This boundary does not own operation payload semantics, credentials, provider
clients, application deployment, owner journals, concrete effectful-history
storage, or authority issuance. EEA-4 admission is owner-neutral. The tests
use non-effecting hosts and authorization adapters; they establish neither
operational integration nor permission to invoke an owner.

See [schematics](schematics.md), [implementation](implementation.md), and the
[effectful execution architecture](effectful/index.md).

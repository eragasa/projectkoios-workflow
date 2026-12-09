# `WorkflowWorkerPlugin` implementation

## Responsibility

Retain a narrow nominal ABC with no service client, marking, scheduler,
persistence, lifecycle-provider, or effect-host methods. An optional pure worker
host supplies exact pure firing requests and captures bounded pure results
through existing SDK records.

Conformance rejects missing or extra pure implementations, descriptor or
manifest disagreement, mutable component collections, duplicate firers, and
initialization that performs external effects. Effectful method descriptors,
intents, and outcomes do not extend this plugin interface.

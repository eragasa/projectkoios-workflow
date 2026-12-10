# `projectkoios.workflow.sdk.worker` architecture

## Responsibility

The SDK worker package remains the compatibility boundary for loading pure
`Firer` integrations advertised by an immutable manifest. It exposes exact pure
implementation capabilities without exposing mutable CPN state.

Effectful Task methods do not extend this plugin into a Workflow-owned effect
worker. Their immutable intents may be consumed by an owner- or host-controlled
system outside this package, and correlated outcomes may return through the SDK
lifecycle records. Execution, persistence, scheduling, authority, leases,
heartbeats, and process supervision remain outside the SDK.

The package-level plugin is not a daemon and does not claim, dispatch, retry,
reconcile, or cancel work by itself.

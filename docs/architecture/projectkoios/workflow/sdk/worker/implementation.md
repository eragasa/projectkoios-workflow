# `projectkoios.workflow.sdk.worker` implementation

## Responsibility

Retain the existing immutable pure integration manifest and nominal pure worker
composition boundary only where required by the current `Firer` implementation.
A validating base checks that every exposed pure implementation agrees with its
manifest and that no unadvertised firer can be invoked.

Do not add an `ExternalLifecycleProvider`, generic effect executor, shell command
surface, scheduler adapter, repository, authority token issuer, or effect host to
this package. Effectful implementation descriptors are immutable compiler inputs
and intent metadata, not worker-loaded executable objects.

Any future host integration consumes serialized effectful intents and produces
serialized correlated outcomes under owner-defined operational policy. That
host contract requires separate ownership and review; it is not inferred from
installed Python packages or the pure worker plugin.

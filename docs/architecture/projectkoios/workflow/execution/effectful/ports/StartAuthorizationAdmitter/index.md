# `StartAuthorizationAdmitter`

## Responsibility

`StartAuthorizationAdmitter` is the Workflow-owned nominal port for a final,
non-effecting current-application authorization check immediately before public
owner start. It is separate from owner preparation and from the owner host.

Its closed result families are `ADMITTED`, `NOT_ADMITTED_OR_STALE`, and
`INDETERMINATE`. Only `ADMITTED` can satisfy the application side of the
pre-start fence. The port does not discover owner state, invoke the operation,
reconcile evidence, cancel work, or convert an `AuthorizationReference` into a
capability.

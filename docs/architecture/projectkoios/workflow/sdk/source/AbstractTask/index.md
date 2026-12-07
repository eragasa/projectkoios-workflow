# `AbstractTask`

> **Status: iteration-2 target; exact public name unaccepted.**

## Responsibility

`AbstractTask` is the legacy candidate name for a nominal Workflow source-language execution role. It does not own canonical Task semantics. When the work originates in `projectkoios.tasks`, the role references one exact Mothership Task revision and may add only Workflow-owned route and composition declarations.

An atomic role declares exactly one execution route: pure owner firing or a separately reviewed effect lifecycle. A Workflow role declares composition and may occupy one parent execution-role position. Runtime occurrence, attempt, result, and run identities remain separate from both the role identity and referenced Mothership Task identity.

The role must not copy or redefine the Mothership Task objective, inputs, outputs, acceptance, non-goals, specialization meaning, or graph assertions. It is not a durable runtime object and executes nothing. Actions, events, CPN transitions, handlers, firers, and provider records are related contracts, not subclasses merely because they participate in execution.

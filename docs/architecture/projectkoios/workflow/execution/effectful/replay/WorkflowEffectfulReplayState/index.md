# `WorkflowEffectfulReplayState`

## Responsibility

`WorkflowEffectfulReplayState` is the immutable projection produced after a
complete retained prefix is validated. It records current marking, current
revision, committed transition count, next occurrence ordinal, optional pending
occurrence, optional retained intent and outcome, and optional settlement.

Pending values are correlated as one chain. An intent cannot exist without its
occurrence, an outcome cannot exist without its intent, and settlement cannot
coexist with pending owner work. The state contains no mutable plan, credential,
path, capability, or owner payload body.

The state is ephemeral reconstruction evidence. It is not independently
persisted and does not replace `RunHistory` as the generic durable authority.

# `HumanDecisionReference` architecture

> **Status: deferred proposed source.** The deterministic first slice stops before this boundary.

## Responsibility

`HumanDecisionReference` is an immutable reference to a decision issued by an authority outside Workflow. It identifies the issuing authority, exact decision scope, decision value, evidence identity, and source revision needed to verify that one required human gate was satisfied.

Workflow may validate, retain, replay, and consume the reference through an explicit admission transition. Workflow must not issue, infer, synthesize, or reinterpret the decision. A technical review result, including one with no blocking findings, cannot substitute for this reference.

# `StartAuthorizationAdmitter` implementation

## Responsibility

The public `admit` template method is final and accepts the exact execution
plan, run identity, compiler-owned binding object, occurrence, attempt,
retained intent, owner intent reference, and correlation-only authorization
reference. It validates plan membership by object identity before delegating to
the protected abstract adapter hook.

The returned frozen typed record must reproduce every correlation field
exactly. Substitution of the run, binding content identity, occurrence, attempt,
intent content identity, owner reference, or authorization reference is
rejected. Concrete Bootstrap composition will own current-grant evaluation;
Workflow owns only this contract and fail-closed result validation.

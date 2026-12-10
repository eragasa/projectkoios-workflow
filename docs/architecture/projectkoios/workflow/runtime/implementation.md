# `projectkoios.workflow.runtime` implementation

> **Status:** provisional architecture candidate.

## Responsibility

Implement route-specific deterministic functions over exact plan bindings and
immutable state. The reusable runtime accepts complete values and returns a
closed next-state, admission decision, intent, or outcome requirement. It does
not perform persistence, scheduling, dispatch, authority issuance, or owner
effects.

For `PURE`, retain the existing validation order: exact plan binding,
authoritative inputs, selected CPN binding, occurrence and attempt correlation,
pure result admission, external output validation, CPN firing, and successor
derivation. A host may atomically persist the resulting evidence, but the pure
state transition remains independently testable.

For `EFFECTFUL`, construct one immutable `EffectfulTaskMethodIntent` from the
exact plan binding, occurrence, attempt, and admitted inputs. Admit only an
outcome correlated to that exact intent and descriptor. Branch on
`EffectfulTaskMethodOutcomeKind`:

- `SUCCEEDED` may supply the declared method result to CPN admission;
- `REJECTED_BEFORE_EFFECT` and `KNOWN_NOT_APPLIED` retain evidence without
  pretending success;
- `FAILED_AFTER_APPLY` retains the declared failure and never restores a
  pre-effect state automatically; and
- `AMBIGUOUS` blocks automatic redispatch and requires host reconciliation.

Replay of a retained terminal outcome is deterministic and performs no host
call. A new attempt is a distinct caller-authorized record, never an implicit
side effect of replay. Cancellation, observation transport, retry policy, and
host recovery remain outside the library unless represented as separately
supplied immutable observations.

For child Workflows, preserve separate plan, run, marking, occurrence, history,
and replay boundaries. Only an exact admitted terminal delivery may supply a
parent method result. Parent and child state transitions remain separate.

Existing experimental SQLite, reservation, worker, pure-action, and child-run
coordination components remain implementation evidence and compatibility code.
They do not redefine the generic library boundary or make a Workflow-owned
service mandatory.

# `projectkoios.workflow.execution.effectful.scheduler` architecture

## Responsibility

The `scheduler` module classifies one observation from the shared private CPN
scheduling kernel for an admitted `WorkflowEffectfulPlan`. Its closed outcomes
are settled, internal routing, exact effectful Task method, or structured
scheduling failure.

The module does not import the canonical enabler or selector directly. It does
not fire a transition, derive occurrence or attempt identities, append history,
prepare or start an owner, or loop over a run. Those behaviors remain outside
EEA-2.

Pure execution retains its existing public scheduler and executor boundaries;
it delegates to the same private kernel without accepting effectful plans.

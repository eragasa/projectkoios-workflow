# `ColoredPetriNetBindingSelector`

> **Proposed source:** `projectkoios.petrinet.cpn.ColoredPetriNetBindingSelector`

## Responsibility

`ColoredPetriNetBindingSelector` is a pure priority and ordering-policy evaluator. When Workflow invokes it with a complete enablement result and any identity-bound directive, it returns one canonical selected binding or a closed failure.

Workflow owns the decision to invoke selection, supplies any authorized directive, and retains selection and replay evidence. The evaluator does not redefine enabledness, reserve tokens, fire a transition, persist a decision, or own replay.

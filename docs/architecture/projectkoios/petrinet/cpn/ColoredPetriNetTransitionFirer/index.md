# `ColoredPetriNetTransitionFirer`

> **Proposed source:** `projectkoios.petrinet.cpn.ColoredPetriNetTransitionFirer`

## Responsibility

`ColoredPetriNetTransitionFirer` performs one pure, identity-closed CPN firing from an exact predecessor marking and selected binding. For an effect-bound transition it also validates an explicit identified external-output binding.

It consumes exact `CONSUME` occurrences, preserves `READ` occurrences, confirms inhibitors, evaluates output inscriptions, and produces successor marking plus audit evidence. Place-capacity enforcement is not part of the current migration baseline. In the lifecycle-subnet candidate, `begin_occurrence` and `commit_occurrence` are separate pure CPN firings; only the success commit emits the reserved logical/domain outputs.

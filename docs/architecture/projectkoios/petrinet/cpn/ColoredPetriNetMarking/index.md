# `ColoredPetriNetMarking`

> **Proposed source:** `projectkoios.petrinet.cpn.ColoredPetriNetMarking`

## Responsibility

`ColoredPetriNetMarking` is the canonical backend-independent net state for one exact definition revision. It maps every place to a bounded multiset of typed token occurrences and has an exact content identity.

Workflow decides which canonical marking revision is authoritative for a run and persists that revision with firing evidence. Operational claims, leases, and attempts surround a marking but do not silently alter the value.

# `CpnMarking`

> **Source:** `projectkoios.petrinet.cpn.markings.CpnMarking`

## Responsibility

`CpnMarking` is the canonical backend-independent net state for one exact definition revision. It maps every place to a bounded multiset of typed token occurrences and carries an owner-scoped `CpnMarkingIdentifier`. The native firer deterministically derives successor identifiers, while the type also admits externally assigned initial-marking identifiers.

`projectkoios.petrinet.cpn.marking.state.CpnMarkingState` owns the explicit current-vocabulary mapping between a marking and standard Project Koios typed JSON. Workflow decides which canonical marking revision is authoritative for a run and persists that revision with firing evidence. Operational claims, leases, and attempts surround a marking but do not silently alter the value.

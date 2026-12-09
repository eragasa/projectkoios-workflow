# `projectkoios.workflow.sdk.cpn.CpnFragment` implementation

## Responsibility

Implement `CpnFragment` as one frozen, slotted, standard Project Koios typed record. Concrete fields use closed immutable record types and canonically ordered tuples. The constructor validates local identity uniqueness, endpoint references, expression bounds, entry and exit boundaries, and the absence of live or executable Python objects.

`_mapping()` exposes the explicit typed semantic mapping. `_from_mapping()` reconstructs typed wire values and delegates all domain invariants to `CpnFragment.__post_init__()`. Content identity hashes the standard canonical serialization of the semantic mapping without storing parallel preimage bytes.

Fragment inheritance, template registries, callable guards, arbitrary expression evaluation, and compatibility aliases are not admitted.

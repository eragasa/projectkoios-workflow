# `projectkoios.workflow.sdk.cpn.CpnFragment` implementation

## Responsibility

Implement `CpnFragment` as one frozen, slotted, standard Project Koios typed record. Concrete fields use closed immutable record types and canonically ordered tuples. The constructor validates local identity uniqueness, endpoint references, expression bounds, entry and exit boundaries, and the absence of live or executable Python objects.

`_mapping()` exposes the explicit typed semantic mapping. Public `from_mapping()` reconstructs typed wire values and delegates domain invariants to `CpnFragment.__post_init__()`, which first calls `super().__post_init__()` for Mothership-owned field validation. Content identity hashes the standard canonical serialization of the semantic mapping without storing parallel preimage bytes.

Fragment inheritance, template registries, callable guards, arbitrary expression evaluation, and compatibility aliases are not admitted.

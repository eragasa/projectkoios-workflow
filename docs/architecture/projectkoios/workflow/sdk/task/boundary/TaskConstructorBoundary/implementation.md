# `TaskConstructorBoundary` implementation

## Responsibility

`TaskConstructorBoundary` is a frozen, slotted typed record containing:

- canonically ordered `TaskArgumentPort` records;
- one `initial_control_port_name`;
- canonically ordered `TaskErrorPort` admission alternatives;
- `contract_version`;
- a content-derived `TaskConstructorBoundaryIdentity`.

Argument ordinals must be contiguous from zero. Roles, error identities, and all referenced port identities must be unique where the closed declaration requires uniqueness. Argument ports must reference fragment entry ports. The initial control and admission-error ports must reference fragment exit ports.

The current record has no representation for defaults, omission, positional-only parameters, keyword-only parameters, `*args`, or `**kwargs`. Those shapes are unsupported until explicit records and semantics are separately accepted.

Identity uses canonical Project Koios typed serialization and excludes the enclosing Task identity. The Task content identity includes the constructor-boundary identity, preventing circular identity ownership.

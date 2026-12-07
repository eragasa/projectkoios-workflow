# `projectkoios.petrinet.snakes.cpn`

## Responsibility

This subpackage owns conversion from ephemeral values produced by the restricted SNAKES runtime into canonical records owned by `projectkoios.petrinet.cpn`. It does not own canonical CPN semantics, construct durable workflow state, or broaden the admitted SNAKES profile.

The owning classes remain in the focused `conversion.py` leaf module. The package initializer is documentation-only and must not re-export classes or become an API registry. Callers import the converters directly from `projectkoios.petrinet.snakes.cpn.conversion`.

See [schematics](schematics.md) and [implementation](implementation.md).

# `projectkoios.petrinet.cpn` architecture

## Responsibility

`projectkoios.petrinet.cpn` owns the canonical Project Koios colored-Petri-net model. It is independent of Workflow scheduling and independent of any execution backend.

The package contains immutable flat definitions, closed color and token values, place-indexed multiset markings, transition bindings, consumed/read/inhibited occurrence evidence, successor markings, validation results, owner-scoped lexical names, runtime identifiers, content identities, and exact semantics versions. It contains no live SNAKES object, plugin, callable, repository, effect handler, Task definition, scientific provider, or mutable run state.

The principal canonical classes are:

- [`BindingState`](binding/state/BindingState/), the canonical serialized state
  of one exact transition binding;
- [`CpnDefinition`](CpnDefinition/);
- [`CpnMarking`](CpnMarking/);
- [`CpnTransitionEnabler`](CpnTransitionEnabler/);
- [`CpnBindingSelector`](CpnBindingSelector/); and
- [`CpnTransitionFirer`](CpnTransitionFirer/).

## Naming and import boundary

Canonical classes use actual `Cpn*` declarations. Owner-scoped lexical keys use `*Identifier`, transition-local variables use `*Name`, canonical SHA-256 identities use `*ContentIdentity`, and algorithm or policy markers use `*Version`. Redundant failure-identity wrappers are prohibited. These declarations are not aliases for `ColoredPetriNet*` classes.

`projectkoios.petrinet.cpn.__init__` is not an export registry. It contains only package documentation and metadata required by packaging. Callers import classes from their owning modules, for example:

- `projectkoios.petrinet.cpn.definitions.CpnDefinition`;
- `projectkoios.petrinet.cpn.binding.variable.name.CpnBindingVariableName`;
- `projectkoios.petrinet.cpn.binding.state.BindingState`;
- `projectkoios.petrinet.cpn.enablement.result.identity.CpnEnablementResultContentIdentity`;
- `projectkoios.petrinet.cpn.transition.enabler.service.CpnTransitionEnabler`;
- `projectkoios.petrinet.cpn.binding.selector.service.CpnBindingSelector`; and
- `projectkoios.petrinet.cpn.transition.firer.service.CpnTransitionFirer`.

The native enabler and firer remain a bounded semantic reference and conformance oracle while the SNAKES adapter is evaluated. A production run selects one authoritative firing backend; the native implementation must not silently remain a competing production engine after SNAKES adoption.

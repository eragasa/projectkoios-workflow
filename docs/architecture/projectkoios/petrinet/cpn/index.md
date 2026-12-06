# `projectkoios.petrinet.cpn` architecture

## Responsibility

`projectkoios.petrinet.cpn` owns the canonical Project Koios colored-Petri-net model. It is independent of Workflow scheduling and independent of any execution backend.

The package contains immutable flat definitions, closed color and token values, place-indexed multiset markings, transition bindings, consumed/read/inhibited occurrence evidence, successor markings, validation results, and deterministic identities. It contains no live SNAKES object, plugin, callable, repository, effect handler, Task definition, scientific provider, or mutable run state.

The principal canonical classes are:

- [`ColoredPetriNetDefinition`](ColoredPetriNetDefinition/);
- [`ColoredPetriNetMarking`](ColoredPetriNetMarking/);
- [`ColoredPetriNetTransitionEnabler`](ColoredPetriNetTransitionEnabler/);
- [`ColoredPetriNetBindingSelector`](ColoredPetriNetBindingSelector/); and
- [`ColoredPetriNetTransitionFirer`](ColoredPetriNetTransitionFirer/).

The native enabler and firer remain a bounded semantic reference and conformance oracle while the SNAKES adapter is evaluated. A production run selects one authoritative firing backend; the native implementation must not silently remain a competing production engine after SNAKES adoption.

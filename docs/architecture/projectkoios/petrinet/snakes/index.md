# `projectkoios.petrinet.snakes` architecture

> **Status: experimental adapter architecture.** An exact SNAKES spike may proceed before production hardening, but production dependency adoption, release, and owner migration remain separately gated.

## Responsibility

`projectkoios.petrinet.snakes` is the narrow adapter from canonical Project Koios Petri-net values to the general-purpose `projectkoios-snakes` runtime.

Inspection of the maintained fork confirms that SNAKES exposes one general `snakes.nets.PetriNet` model rather than a separate CPN package. The same core classes represent low-level P/T nets and high-level colored nets:

- `PetriNet`, `Place`, `Transition`, `Marking`, and `StateGraph`;
- typed or arbitrary token values and place constraints;
- `Value`, `Variable`, `Expression`, `Test`, `Inhibitor`, `MultiArc`, and `Flush` annotations; and
- enabled substitutions through `Transition.modes()` followed by `Transition.fire()`.

For that reason this adapter is a sibling of [`projectkoios.petrinet.cpn`](../cpn/), not its child. The first supported Project Koios profile consumes only canonical CPN definitions and markings, but the SNAKES package boundary accurately reflects the external runtime's broader Petri-net scope.

The adapter reconstructs one ephemeral trusted SNAKES net, enumerates modes, fires one explicitly selected mode, and converts the result back into canonical CPN values. It never persists or exports a live SNAKES object.

The first exact spike revision is `projectkoios-snakes` commit `c959528c3b35c12563b7ba291ca036e1ebb58f7e`, distribution version `0.9.33`. That pin is experimental evidence, not a production-support claim.

The central class boundary is [`SnakesExecutionEngine`](SnakesExecutionEngine/), declared in `projectkoios.petrinet.snakes.engine`. Callers import it from that owning module. The package initializer contains documentation only and does not act as an export registry.

The implementation is decomposed into explicit collaborators:

- `runtime.py` owns the nominal `SnakesRuntimeLoader` abstract base class and exact-revision `ExactSnakesRuntimeLoader`;
- `validation.py` owns `SnakesProfileValidator` and the closed expression compiler;
- `translation.py` owns `SnakesNetTranslator` and constructs ephemeral SNAKES objects;
- `cpn/conversion.py` owns `SnakesModeToCpnBindingConverter` and `SnakesFiringToCpnConverter` for conversion from ephemeral SNAKES modes and firings into canonical CPN bindings, audits, and successor markings;
- `conformance.py` owns `SnakesConformanceOracle` for canonical semantic comparison; and
- `errors.py` owns the closed adapter failure categories.

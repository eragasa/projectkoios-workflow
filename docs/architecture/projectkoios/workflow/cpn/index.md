# `projectkoios.workflow.cpn` architecture

## Responsibility

The CPN package owns the sole authoritative executable process semantics and the deterministic composition that produces executable definitions. The selected production direction uses the restricted [`projectkoios.workflow.cpn.snakes`](snakes/) adapter for cyclic colored-Petri-net enablement and firing while Workflow retains canonical definitions, markings, binding selection, durable history, effects, restart, and replay.

The existing native colored-Petri-net package may remain as a canonical interchange validator and conformance oracle during migration. It must not remain a second production firing engine.

The CPN boundary contains no scheduler, database, external effect, scientific rule, or application status model. The SNAKES profile rejects arbitrary plugins, imports, callables, Python expressions, pickle, and untrusted PNML. Operational services surround the engine without changing its net semantics.

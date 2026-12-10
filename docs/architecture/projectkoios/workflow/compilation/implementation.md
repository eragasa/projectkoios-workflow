# `projectkoios.workflow.compilation` implementation

## Responsibility

Preserve deterministic source-model compilation and strict separation between
semantic plans and later operational hosting. Compiler APIs consume immutable
requests, validate exact closed inventories, and never return partially trusted
artifacts.

The compiler validates Task membership, route enum values, pure and effectful
selection coverage, child Workflow boundaries, input/export contracts, acyclic
references, fragment composition, exact connection compatibility, transition
association, and canonical flat CPN output.

Pure bindings retain exact `Firer` descriptors and manifests. Effectful bindings
retain exact effectful-method descriptors and manifests. Neither contains a live
callable. Changing a selected semantic implementation changes the plan;
changing a host location, worker process, storage system, or runtime authority
does not.

The compiler and any optional deployment linker fire no transition, invoke no
Task, construct no owner implementation, dispatch no effect, and create no run.
Canonical definition and marking codecs remain reconstruction primitives rather
than operational authorization.

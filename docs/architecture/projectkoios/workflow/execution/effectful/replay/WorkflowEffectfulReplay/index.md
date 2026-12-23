# `WorkflowEffectfulReplay`

## Responsibility

`WorkflowEffectfulReplay` is the non-subclassable pure validator for retained
EEA-3 effectful history. Its constructor receives the exact host inventory only
for query-only owner record loaders; it never obtains or invokes host prepare or
start behavior during replay.

`replay()` requires the admitted effectful plan, complete run history, and exact
initial marking. It consumes the transition bound retained by run admission and
validates admission,
transition ordinals, predecessor revisions, selected binding evidence,
occurrence identities, retained intent and outcome references, success
admission, deterministic CPN successor evidence, and settlement.

The class returns `WorkflowEffectfulReplayState` or raises on mismatch,
unavailable retained owner evidence, or unsupported external CPN outputs. It
performs no generic or owner mutation.

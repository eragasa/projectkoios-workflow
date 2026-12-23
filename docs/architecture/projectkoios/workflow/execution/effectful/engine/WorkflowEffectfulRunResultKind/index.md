# `WorkflowEffectfulRunResultKind`

## Responsibility

`WorkflowEffectfulRunResultKind` is the closed technical classification for one
bounded engine call. It separates settled and progressed Workflow observations
from exact owner-outcome pauses, waits for owner evidence, generic-history
conflict, repository indeterminacy, incompatibility, and technical error.

The enum does not replace the five SDK owner outcome kinds. Only `PAUSED` is
correlated with one exact non-success owner outcome; repository and engine
failures remain technical families with no claim about whether an owner effect
occurred.

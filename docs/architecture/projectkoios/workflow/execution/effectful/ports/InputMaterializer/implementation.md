# `InputMaterializer` implementation

## Responsibility

`InputMaterializer` is an `ABC` with a final `materialize` method and one
protected `_materialize` adapter hook. It rejects structurally equal but
reconstructed implementation bindings by requiring object identity membership
in the compiler plan tuple.

Before delegation it validates exact argument types, nonnegative ordinal,
transition correlation, and compiled CPN identity. After delegation it requires
an exact tuple of `WorkflowInlinePayload`, validates each descriptor contract,
and enforces per-descriptor count and byte bounds.

The focused substitution test proves the adapter hook remains uncalled for a
foreign equal binding.

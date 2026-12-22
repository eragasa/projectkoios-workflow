# `InputMaterializer` architecture

## Responsibility

`InputMaterializer` is the nominal pure boundary that produces the exact
ordered bounded SDK inline payload tuple for one selected effectful compiler
binding before an attempt identity exists.

It receives `execution_plan`, `marking_state`, `binding_state`,
`implementation_binding`, `occurrence_identity`, `attempt_ordinal`, and
`authorization_reference`. It cannot mint authority or invoke an owner.
The final boundary validates descriptor roles, identities, media types, counts,
and byte limits.

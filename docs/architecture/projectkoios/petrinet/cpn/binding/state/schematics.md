# `projectkoios.petrinet.cpn.binding.state` schematics

## Responsibility

```mermaid
classDiagram
    class BindingState {
      +CpnTransitionName transition_name
      +tuple variables
      +from_binding(binding)
      +to_binding()
      +from_mapping(values)
    }
    class BindingVariableState {
      +CpnBindingVariableName name
      +CpnValue value
      +from_mapping(values)
    }
    BindingState "1" *-- "0..*" BindingVariableState
```

The class relation represents immutable composition. Assignment order remains
part of the state and therefore part of any consumer's deterministic digest.

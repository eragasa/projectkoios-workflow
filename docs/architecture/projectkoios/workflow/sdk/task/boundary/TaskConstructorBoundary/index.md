# `TaskConstructorBoundary` architecture

> **Status:** unreleased architecture candidate.

## Responsibility

`TaskConstructorBoundary` declares how a Task mini-CPN admits its initial inputs. It contains canonically ordered argument-port declarations, one initial control-port identity, an optional closed set of declared admission-error ports, and a contract version.

The boundary does not bind constructor values and does not represent a Python constructor call. Supplied values or payload references belong to separate binding or connection records. Successful admission produces the initial control condition represented by the declared control port.

The boundary contains no enclosing Task identity, callable, allocator, live Task object, provider, mutable marking, or runtime result. Its identity is derived only from its own declaration state.

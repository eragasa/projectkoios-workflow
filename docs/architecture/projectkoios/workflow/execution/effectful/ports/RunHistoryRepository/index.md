# `RunHistoryRepository` architecture

## Responsibility

`RunHistoryRepository` is the nominal generic-history authority selected for
one run. It exposes bounded complete-prefix load and compare-and-append against
an exact expected predecessor. Its stable opaque `repository_reference` must
match run admission and all trusted loaded history.

`HistoryLoadStatus` contains only load outcomes; `HistoryAppendStatus` contains
only append outcomes. `HistoryLoadResult` and `HistoryAppendResult` retain the
corresponding status plus a trusted record or failure reference. The interface
does not claim concrete storage, multi-writer leasing, or owner-journal
authority.

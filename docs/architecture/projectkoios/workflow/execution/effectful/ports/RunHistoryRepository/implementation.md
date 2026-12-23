# `RunHistoryRepository` implementation

## Responsibility

`RunHistoryRepository` is an `ABC` with final `load` and `compare_and_append` template
methods. Subclasses implement `_load` and `_compare_and_append`; replacing the
public methods is rejected during class construction.

Load enforces a positive hard event bound and verifies returned history key,
repository reference, and count. Compare-and-append verifies the proposed
history key and predecessor before delegation, requires first-event repository
admission correlation, and accepts only an exact event acknowledgement.

EEA-1 supplies no concrete subclass. Application composition owns backend
selection, durability, and operational recovery.

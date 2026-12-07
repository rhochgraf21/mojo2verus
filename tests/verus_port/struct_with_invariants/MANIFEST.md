# struct_with_invariants.rs

4 cases: 0 ported, 4 not portable.

Every case uses the `struct_with_invariants!` macro with `vstd::atomic_ghost` atomics (`AtomicPtr`,
`AtomicUsize`, `AtomicBool` with ghost permissions) and `invariant on .. is ..` atomic invariants (one also uses
`PCell` and `PhantomData`). mojo2verus has no atomics, atomic invariants, ghost permissions or macros
(communicating tasks/atomics are rejected; README "Not yet").

| case | status | reason | verdict match |
|---|---|---|---|
| struct_with_invariants_assoc_type_prefix | not portable | `struct_with_invariants!`, `AtomicPtr`, associated types, `PhantomData` | n/a |
| struct_with_invariants_const_usage | not portable | `struct_with_invariants!`, `AtomicUsize` invariant | n/a |
| struct_with_invariants_const_generics | not portable | `struct_with_invariants!`, `AtomicBool`, `PCell` array | n/a |
| struct_with_invariants_user_type_with_const_generics | not portable | `struct_with_invariants!`, `AtomicBool` | n/a |

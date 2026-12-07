# atomics.rs

25 cases: 9 ported (9/9 verdicts match Verus), 16 not portable.

atomics.rs tests the `#[verifier(atomic)]` discipline of `open_atomic_invariant!` with an `external_body`
`atomic_op()`. Mojo has no user-declared atomic functions, so each `atomic_op()` is a real atomic step: a load of
an atomic `a` whose permission is the invariant's token (`AtomicInvariant[AtomicCellId, PermissionU64, "pred"]`,
`pred(k, p) = p.patomic() == k`, `@requires(i.constant() == a.id())`). The generic `A, B: InvariantPredicate<A, u8>`
becomes this fixed predicate (Mojo has no predicate type parameter and a `u8` is not a token). The
`reject` ports are rejected by Verus itself on the emitted `open_atomic_invariant!` with the same message.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| one_atomic_ok | ported | `atomic_op()` -> `_ = a.load(inner)` (see header) | yes (expect ok, got ok) |
| two_atomic_fail | ported | two loads in one opening | yes (expect reject, got rejected at verus: "cannot contain more than one atomic operation") |
| non_atomic_fail | ported | plain `def non_atomic_op()` called in the opening | yes (expect reject, got rejected at verus: "cannot contain non-atomic operations") |
| if_ok | ported |  | yes (expect ok, got ok) |
| proof_call_ok | ported | `proof { proof_op(); }` -> `use_lemma(proof_op())` | yes (expect ok, got ok) |
| assign_ok | ported |  | yes (expect ok, got ok) |
| loop_fail | ported | `@partial` for exec_allows_no_decreases_clause | yes (expect reject, got rejected at verus: "cannot contain an 'exec' loop") |
| untrusted_atomic_success | not portable | `#[verifier(atomic)]` on user functions has no Mojo counterpart | n/a |
| untrusted_atomic_fail | not portable | `#[verifier(atomic)]` attribute | n/a |
| untrusted_atomic_fail2 | not portable | `#[verifier(atomic)]` attribute | n/a |
| nonatomic_everything_ok | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| two_atomic_fail_nest1 | not portable | nested in `open_local_invariant!` (LocalInvariant) | n/a |
| two_atomic_fail_nest2 | not portable | nests `open_local_invariant!` (LocalInvariant) | n/a |
| call_closure_from_inside_atomic | ported | closure `|| {}` -> nested `def t()` defined before the opening | yes (expect reject, got rejected at verus: "cannot contain non-atomic operations") |
| call_closure_from_inside_atomic2 | not portable | `#[verifier(atomic)]` attribute | n/a |
| call_closure_from_inside_local | not portable | LocalInvariant | n/a |
| call_closure_and_open_inv_inside | not portable | LocalInvariant | n/a |
| call_closure_and_open_inv_inside_atomic | not portable | `let t;` assigned a closure inside the opening and called after it: a Mojo nested `def` inside the `with` body is scoped to it (`mojo build`: "use of unknown declaration 't'"), and capturing `inv` in it fails ("Could not infer capture convention") | n/a |
| call_closure_and_open_inv_inside_atomic_fail | ported | closure defined and called inside the opening | yes (expect reject, got rejected at verus: "cannot contain non-atomic operations") |
| atomic_trait_disallowed_issue754 | not portable | `#[verifier(atomic)]` attribute on trait functions | n/a |
| atomic_trait_allowed2_issue754 | not portable | `#[verifier(atomic)]` attribute on trait functions | n/a |
| atomic_recursion1 | not portable | `#[verifier(atomic)]` attribute | n/a |
| atomic_recursion2 | not portable | `#[verifier(atomic)]` attribute | n/a |
| open_atomic_invariant_in_proof | not portable | `open_atomic_invariant_in_proof!`, `OpenInvariantCredit`, `opens_invariants any` (openings in proof functions are not supported) | n/a |
| open_local_invariant_in_proof | not portable | LocalInvariant, credits | n/a |

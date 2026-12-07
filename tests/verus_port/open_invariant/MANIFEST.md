# open_invariant.rs

73 cases: 12 ported (12/12 verdicts match Verus), 61 not portable (23 are the `_local` LocalInvariant twins).

Ports use `AtomicInvariant[Int, U8Tok, "pred"]` and `with open_atomic_invariant(i) as inner:`. The generic
`B: InvariantPredicate<A, u8>` is instantiated with `inv(k, v) = v == k` (so `i.inv(c)` is `i.constant() == c`),
and the `u8` token is a `@ghost struct U8Tok` with a `set` method (`proof { inner = c; }` -> `inner.set(c)`):
invariant contents must be tokens, and a token cannot be passed in a spec, so `i.inv(v)` itself is not writable.
Assigning a new token (`inner = U8Tok(0)`) is emitted as `inner = Tracked(U8Tok::new(0))` and fails in rustc
(translator gap; `set` is used instead).

| case | status | reason / notes | verdict match |
|---|---|---|---|
| basic_usage | ported | `proof { inner = 0u8; }` -> `inner.set(0)`; `i.inv(0)` -> `i.constant() == 0`; the two shadowed `let tracked x = Foo {}` -> `x`, `x2` (`@ghost struct Foo`) | yes (expect ok, got ok) |
| basic_usage_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| basic_usage2 | ported |  | yes (expect ok, got ok) |
| basic_usage2_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| inv_fail | ported | Verus's "Cannot show invariant holds at end of block" is a verification failure (`// FAILS`), so `fail 1` | yes (expect fail 1, got fail 1) |
| inv_fail_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| nested_failure | ported | same invariant opened twice (namespace not in the mask) | yes (expect fail 1, got fail 1) |
| nested_failure_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| nested_good | ported | `i.namespace() == 0`, `j.namespace() == 1` in `@requires` (m2v creates every invariant with namespace 0, so no caller can meet them; the function itself verifies) | yes (expect ok, got ok) |
| nested_good_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| full_call_empty | ported | `opens_invariants none` on the proof fn dropped (the default for proof functions) | yes (expect ok, got ok) |
| full_call_empty_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| open_call_full | not portable | `opens_invariants any` clause | n/a |
| open_call_full_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| empty_open | not portable | `opens_invariants none` clause on an exec function | n/a |
| empty_open_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| open_inv_in_spec | not portable | `open_atomic_invariant_in_proof!` in a spec fn, credits | n/a |
| open_inv_in_spec_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| inv_header_in_spec | not portable | `opens_invariants` clause | n/a |
| inv_header_in_spec_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| open_inv_in_proof | not portable | `open_atomic_invariant_in_proof!` / `OpenInvariantCredit` (openings in proof functions are not supported) | n/a |
| open_inv_in_proof_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| inv_exec | ported | the exec-mode `i: AtomicInvariant` argument has the same Mojo form as `Tracked(i)` | yes (expect ok, got ok) |
| inv_exec_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| inv_cannot_be_spec | not portable | `Ghost(i)` (a spec-mode invariant) has no Mojo form | n/a |
| inv_cannot_be_spec_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| spend_credit_twice | not portable | `OpenInvariantCredit`, `open_atomic_invariant_in_proof!` | n/a |
| spend_credit_twice_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| create_credit_in_proof | not portable | `OpenInvariantCredit`, `open_atomic_invariant_in_proof!` | n/a |
| create_credit_in_proof_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| inv_lifetime | not portable | `AtomicInvariant::into_inner` is not in m2v | n/a |
| inv_lifetime_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| return_early | ported |  | yes (expect reject, got rejected at verus: "invariant block might exit early") |
| return_early_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| return_early_nested | ported |  | yes (expect reject, got rejected at verus: "invariant block might exit early") |
| return_early_nested_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| break_early | ported |  | yes (expect reject, got rejected at verus: "invariant block might exit early") |
| break_early_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| continue_early | ported | the Verus body is a `break` (same as break_early) | yes (expect reject, got rejected at verus: "invariant block might exit early") |
| continue_early_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| return_early_proof | not portable | `open_atomic_invariant_in_proof!` | n/a |
| return_early_proof_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| break_early_proof | not portable | `open_atomic_invariant_in_proof!` | n/a |
| break_early_proof_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| continue_early_proof | not portable | `open_atomic_invariant_in_proof!` | n/a |
| continue_early_proof_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| exec_code_in_inv_block | ported | `opens_invariants none` on exec_fn dropped (the call is non-atomic either way) | yes (expect reject, got rejected at verus: "cannot contain non-atomic operations") |
| into_inner_atomic | not portable | `AtomicInvariant::into_inner` is not in m2v | n/a |
| into_inner_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| mixup1 | not portable | `LocalInvariant` / `open_local_invariant!` (Rust type error) | n/a |
| mixup2 | not portable | `LocalInvariant` / `open_local_invariant!` (Rust type error) | n/a |
| nest_local_loop_local | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| never_terminate_in_invariant | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| opens_invariants_concrete | not portable | `opens_invariants [..]` masks | n/a |
| opens_invariants_wrong_type | not portable | `opens_invariants` clause | n/a |
| opens_invariants_private_fn | not portable | `opens_invariants` clause | n/a |
| opens_invariants_mode | not portable | `opens_invariants` clause | n/a |
| opens_invariants_trait_method_impl | not portable | `opens_invariants` clause on trait methods | n/a |
| opens_invariants_trait_method_impl2 | not portable | `opens_invariants` clause on trait methods | n/a |
| opens_invariants_trait_method_impl3 | not portable | `opens_invariants` clause on trait methods | n/a |
| opens_invariants_trait_method_impl4 | not portable | `opens_invariants` clause on trait methods | n/a |
| opens_invariants_trait_method_impl5 | not portable | `opens_invariants` clause on trait methods | n/a |
| local_invariant_non_termination_into_inner_issue1102 | not portable | `LocalInvariant` / `open_local_invariant!`, into_inner | n/a |
| inv_typ_invariants | not portable | `LocalInvariant` / `open_local_invariant!` | n/a |
| switching_inv_to_a_different_const_should_still_use_original_const | not portable | reassigns the invariant (`i = AtomicInvariant::new(..)`) inside its own opening in a proof block; `u8` token/`u8` key compared with `inv(inner)` | n/a |
| traits_in_sig_issue1304 | not portable | `opens_invariants` on a trait method; invariant as a struct field | n/a |
| opens_invariants_set | not portable | `open_atomic_invariant_in_proof!`, `opens_invariants s` (ISet mask) | n/a |
| opens_invariants_set_fails | not portable | `open_atomic_invariant_in_proof!`, `opens_invariants s` | n/a |
| local_inv_lifetime_checking | not portable | `LocalInvariant` / `open_local_invariant!` (Rust borrow errors) | n/a |
| local_inv_lifetime_checking2 | not portable | `LocalInvariant` / `open_local_invariant!` (Rust borrow errors) | n/a |
| local_inv_lifetime_checking3 | not portable | `LocalInvariant` / `open_local_invariant!` (Rust borrow errors) | n/a |
| local_inv_lifetime_checking4 | not portable | `LocalInvariant` / `open_local_invariant!` (Rust borrow errors) | n/a |
| local_inv_lifetime_checking5 | not portable | `LocalInvariant` / `open_local_invariant!` (Rust borrow errors) | n/a |

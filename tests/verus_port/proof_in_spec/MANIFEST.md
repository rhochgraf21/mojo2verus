# proof_in_spec.rs

30 cases: 19 ported, 11 not portable; 3/19 ported verdicts match Verus (all 3 for an unrelated reason).

`proof { ... }` blocks inside a (recursive) spec fn body are ported as the obvious DSL extension: the proof
statements (`prove`, `assume`, `use_lemma`, `prove(e, by=lemma())`) written directly in the `@spec` body before
its `return`. GAP (missing feature): mojo2verus rejects every statement other than return/if/var in a `@spec`
body ("unsupported statement in @spec function (only return/if/var)"), so all ported cases are rejected at
translation. `uninterp spec fn` -> `@spec @trusted` bodyless def; `admit()` -> `assume(False)`.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| rec_assume | ported | gap: proof statements in `@spec` body | no (expect ok, got translate failure) |
| rec_assert_false | ported | gap: proof statements in `@spec` body | no (expect fail 1, got translate failure) |
| rec_assert_assume | not portable | `decreases i when i > 3` (`decreases_when`) has no DSL counterpart | n/a |
| rec_assert_bitvector1 | ported | `assert(..) by(bit_vector) requires ..` -> `prove(.., by=bit_vector, requires=(..,))`; gap: proof statements in `@spec` body | no (expect ok, got translate failure) |
| rec_assert_bitvector2 | ported | gap: proof statements in `@spec` body | no (expect fail 1, got translate failure) |
| rec_assert_bitvector3 | ported | gap: proof statements in `@spec` body | no (expect fail 1, got translate failure) |
| rec_assert_result | ported | gap: proof statements in `@spec` body | no (expect ok, got translate failure) |
| rec_proof_ok | ported | gap: proof statements in `@spec` body | no (expect ok, got translate failure) |
| rec_proof_fails_requires | ported | gap: proof statements in `@spec` body | no (expect fail 1, got translate failure) |
| rec_proof_ineffective | ported | gap: proof statements in `@spec` body | no (expect fail 1, got translate failure) |
| rec_proof_ok_by | ported | `assert(e) by { is_one(); }` -> `prove(e, by=is_one())`; gap: proof statements in `@spec` body | no (expect ok, got translate failure) |
| rec_proof_fails_requires_by | ported | gap: proof statements in `@spec` body | no (expect fail 1, got translate failure) |
| rec_proof_ineffective_by | ported | gap: proof statements in `@spec` body | no (expect fail 1, got translate failure) |
| rec_proof_by_fails | ported | gap: proof statements in `@spec` body | no (expect fail 1, got translate failure) |
| nonrecursive_not_yet_supported1 | ported | Verus rejects proof blocks in non-recursive spec fns; mojo2verus rejects all proof statements in `@spec` bodies | yes (reject) |
| nonrecursive_not_yet_supported2 | ported | as above (has `decreases` but is not recursive) | yes (reject) |
| non_spec_fn_not_yet_supported | not portable | proof block inside a block expression `let x: int = { proof {..}; 3 }` (Mojo has no block expressions) | n/a |
| return_not_allowed | not portable | `return` inside a proof block; in the DSL a `return` in a `@spec` body is an ordinary spec return, so the distinction cannot be written | n/a |
| assign_not_allowed | not portable | block expression with a proof block assigning an outer variable | n/a |
| tracked_not_allowed1 | not portable | `tracked` values | n/a |
| tracked_not_allowed2 | not portable | `tracked` values in a block expression | n/a |
| rec_cycle1 | not portable | proof block used as a value (`let x = proof { p() }`) | n/a |
| rec_cycle2 | not portable | `decreases i when i > 0` | n/a |
| rec_cycle3 | ported | gap: proof statements in `@spec` body | no (expect fail 2, got translate failure) |
| rec_cycle4 | ported | `decreases 1int` -> `@decreases(1)`; gap: proof statements in `@spec` body | no (expect fail 2, got translate failure) |
| rec_cycle5 | ported | Verus rejects for the missing `decreases` on `p`; mojo2verus rejects for the proof statement in the `@spec` body (right verdict, wrong reason) | yes (reject) |
| proof_inside_pure1 | not portable | proof block inside a `choose` closure body (a Mojo lambda body is a single expression) | n/a |
| proof_inside_pure2 | not portable | as above | n/a |
| proof_inside_pure3 | not portable | as above | n/a |
| rec_spinoff_prover | ported | `#[verifier::spinoff_prover]` dropped; gap: proof statements in `@spec` body | no (expect ok, got translate failure) |

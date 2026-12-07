# no_cheating.rs

10 cases: 0 ported, 10 not portable.

Every case runs Verus with `--no-cheating`, which turns each `assume`, `admit`, `#[verifier::external_body]`,
`assume_specification`, `#[via_fn]` external body and `#[verifier::assume_termination]` into an error.
mojo2verus has no such mode: `assume(e)` is accepted and reported as trusted, the port harness cannot pass
Verus flags, and every generated crate contains trusted `external_body` prelude items (IO, print, `MojoError`,
the length-fits-in-`Int` fact), so `--no-cheating` could not be enabled on mojo2verus output at all. Several cases
also use Verus-only items (`external_body` trait methods, `assume_specification`, `decreases .. via`).

Cases: test_no_cheating_external_body, test_no_cheating_external_body_trait,
test_no_cheating_external_body_trait_impl, test_no_cheating_assume, test_no_cheating_admit,
test_no_cheating_assume_proof_block, test_no_cheating_admit_proof_block, test_no_cheating_assume_spec,
test_no_cheating_via_fn, test_no_cheating_admit_exec_allows_no_decreases_clause — all not portable (n/a).

# inline.rs

11 cases: 4 ported, 7 not portable; 2/4 ported verdicts match Verus.

`#[verifier(inline)]` (expand a spec fn at its use sites) has no Mojo counterpart. Cases whose verdict does
not depend on the inlining are ported with the attribute dropped; attribute well-formedness errors are not.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test1 | not portable | the verdict depends on inlining: `requires forall\|i\| fy(i)` only proves `fx(7)` because inlining makes the trigger `fx(i)` (with the attribute dropped, `fx(7)`/`fpx(7u8)` fail). Side observation while trying: `fpx(UInt8(7))` in a spec was monomorphized as `fpx__int(7int)`, not at `UInt8` | n/a |
| test_private_fails | not portable | `inline` + `closed` visibility error | n/a |
| test_nonspec_fails | not portable | `inline` on a proof fn error | n/a |
| test_rec_fails1 | not portable | `inline` on a fn with `decreases` error | n/a |
| test_rec_fails2 | ported | attribute dropped; rejected for the recursive spec fn without `decreases` | yes (reject) |
| test_no_body_fails | not portable | `inline` on a bodyless fn error | n/a |
| test_spec_fn | not portable | `hide(f2)` (hiding a non-opaque fn) and inline-vs-hide interaction | n/a |
| test_ensures_type_inference | ported | attribute dropped | yes (ok) |
| inline_poly | ported | attribute dropped; `Set<A>` -> `Set[A]`. GAP (missing): generic element type of a spec `Set` rejected ("Set keys must be integers or Bool") | no (expect fail 1, got translate failure) |
| inline_poly_assoc_type | not portable | `View` trait with associated type, lifetimes, slices `&'a [u8]` | n/a |
| default_impl_issue1407 | ported | attribute dropped; `&T` -> borrowed arg. GAP (design: monomorphization): uninstantiated generic `test5[T: Tr]` is never checked, so only test4's failure is reported | no (expect fail 2, got fail 1) |

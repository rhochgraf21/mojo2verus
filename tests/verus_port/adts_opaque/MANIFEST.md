# adts_opaque.rs

10 cases: 3 ported, 7 not portable; 3/3 ported verdicts match Verus.

Most cases test datatype/field visibility across inline modules (`mod M1`/`mod M2`, private fields, `closed`
vs `open` spec fns, `opaque_outside_module`). Mojo has no inline modules or field privacy, so those checks have
no counterpart; cases whose verdict does not depend on module boundaries are ported in one file.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_needs_pub_abstract | not portable | field access to a private field from an `open` spec fn (module visibility error) | n/a |
| test_needs_pub_abstract2 | not portable | constructor with a private field in an `open` spec fn (visibility error) | n/a |
| test_needs_pub_abstract3 | not portable | constructor of a private enum in an `open` spec fn (visibility error) | n/a |
| test_field_access_for_non_pub_datatype | not portable | field of a private struct in a `pub open` spec fn (visibility error) | n/a |
| test_transparent_struct_1 | ported | modules collapsed; `nat` field -> `UInt` | yes (ok) |
| test_opaque_struct_1 | ported | modules collapsed (so `closed` has no effect); `nat` field -> `UInt` | yes (ok) |
| test_opaque_fn | ported | `#[verifier(opaque)]` method -> `@spec @opaque`; `reveal(A::always)` -> `reveal(A.always)` | yes (ok) |
| test_opaque_fn_modules_within | not portable | `#[verifier(opaque_outside_module)]` (module-relative opacity) | n/a |
| test_opaque_fn_modules_pass | not portable | `opaque_outside_module` revealed from another module | n/a |
| test_opaque_fn_modules_fail | not portable | `opaque_outside_module` not revealed in another module | n/a |

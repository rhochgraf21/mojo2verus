# integer_ring.rs

`by(integer_ring)` / `#[verifier::integer_ring]` on a proof fn is `@integer_ring` (mirrors `@nonlinear`). Every case is
`#[ignore]`d in Verus unless built with `--features singular`; this machine has no Singular either.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| simple_1 | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| simple_2 | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| mont_mul_1 | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| mont_mul_2 | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| wide_mul | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| uninterpreted_function | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| simple_fail_1 | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| simple_fail_2 | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| wide_mul_fail | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| type_fail | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| reserved_keyword | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| div_by_zero_fail | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| mul_mod_noop | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| mul_mod_noop_fail_1 | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| mul_mod_noop_fail_2 | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| gt_not_supported | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| lt_not_supported | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| warnings | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| unary_minus_fail_1 | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| unary_minus_ok | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| overflow_bad1_issue3181 | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| overflow_bad2_issue3181 | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |
| overflow_good_issue3181 | ported |  | **no** — missing feature: `@integer_ring` ("unknown decorator @integer_ring"); also no Singular in this Verus build |

# loop_isolation_boundary.rs

4 cases, 0 ported. Every case tests the Verus-internal block attribute
`#[verus::internal(loop_isolation_boundary)]` under Verus's default loop isolation; Mojo has no
counterpart (no attributed blocks), and mojo2verus emits every function with `loop_isolation(false)`.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| basic | not portable | `#[verus::internal(loop_isolation_boundary)]` block attribute (Verus-internal); verdict depends on loop isolation | n/a |
| param_not_equal_to_old | not portable | same internal attribute; also `*old(x)` inside a loop body | n/a |
| closure_param_not_equal_to_old | not portable | same internal attribute inside closures with `&mut` params | n/a |
| with_match | not portable | same internal attribute; `match` arm whose body is a `while` expression | n/a |

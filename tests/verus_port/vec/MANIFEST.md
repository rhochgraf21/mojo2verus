# vec.rs

3 cases: 2 ported (0 verdicts match), 1 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_vec_into_iter | ported | expect ok, got translate failure; gap (missing feature): spec comparison of a List with a list literal (typed as an Array) rejected; List `insert`/`extend`/`clear`/`pop(i)`/`swap_elements` are also not supported (List methods are append/pop/copy only) | no |
| test_vec_dec | not portable | recursive struct `Tree { children: Vec<Tree> }` with structural `decreases *tree` | n/a |
| test_vec_as_ref | ported | expect fail 1, got translate failure; gap (missing feature): `Span(...)` unknown to the translator | no |

# ext_equal.rs

29 cases: 14 ported (6 verdicts match), 15 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_fn | not portable | `spec_fn` values and their extensional equality | n/a |
| test_fn_fails | not portable | `spec_fn` values | n/a |
| test_seq | not portable | the failing function tests the scope of `#[verifier::auto_ext_equal(assert)]` (not in ensures); Mojo spec `==` on lists is always extensional | n/a |
| test_seq_fails1 | ported | expect fail 1, got fail 1 | yes |
| test_seq_fails2 | ported | expect fail 1, got fail 1 | yes |
| test_set | ported | expect ok, got verus failure; gap (translator bug): `forall(UInt8, lambda i: ... i in s ...)` casts the binder `(i as int) as u8`, so Verus infers no trigger | no |
| test_set_fails1 | ported | expect fail 1, got verus failure; gap (translator bug): `forall(UInt8, lambda i: ... i in s ...)` casts the binder `(i as int) as u8`, so Verus infers no trigger | no |
| test_set_fails2 | ported | expect fail 1, got verus failure; gap (translator bug): `forall(UInt8, lambda i: ... i in s ...)` casts the binder `(i as int) as u8`, so Verus infers no trigger | no |
| test_map | ported | expect ok, got verus failure; gap (translator bug): `forall(UInt8, lambda i: ... i in s ...)` casts the binder `(i as int) as u8`, so Verus infers no trigger | no |
| test_map_fails1 | ported | expect fail 1, got verus failure; gap (translator bug): `forall(UInt8, lambda i: ... i in s ...)` casts the binder `(i as int) as u8`, so Verus infers no trigger | no |
| test_map_fails2 | ported | expect fail 1, got verus failure; gap (translator bug): `forall(UInt8, lambda i: ... i in s ...)` casts the binder `(i as int) as u8`, so Verus infers no trigger | no |
| test_seq_not_deep | ported | expect ok, got verus failure; gap (translator bug): spec `==` on `List[List[T]]` emits `=~=` (shallow) instead of deep `=~~=` (after `prove(s1[0] == s2[0])`, `s1 == s2` still needs the outer =~= on Seq<Vec<u8>> views) | no |
| test_seq_not_deep_fails | not portable | tests that `=~=` is shallow; Mojo has only (deep) `==` | n/a |
| test_seq_deep | ported | expect ok, got verus failure; gap (translator bug): spec `==` on `List[List[T]]` emits `=~=` (shallow) instead of deep `=~~=` | no |
| test_seq_deep_fails1 | ported | expect fail 1, got fail 1 | yes |
| test_seq_deep_fails2 | ported | expect fail 1, got fail 1 | yes |
| test_seq_deep_fails3 | ported | expect fail 1, got fail 1 | yes |
| test_list | not portable | recursive `enum List { Cons(Seq<u8>, Box<List>) }` with `#[verifier::ext_equal]` | n/a |
| test_list_fails1 | not portable | recursive enum, `#[verifier::ext_equal]` attribute | n/a |
| test_list_fails2 | not portable | recursive enum, `#[verifier::ext_equal]` attribute | n/a |
| test_list_deep | not portable | recursive enum, `#[verifier::ext_equal]` attribute | n/a |
| test_list_deep_fail | not portable | recursive enum, `#[verifier::ext_equal]` attribute | n/a |
| test_seq4 | not portable | `#[verifier::ext_equal]` struct with `closed spec fn spec_index` and modules | n/a |
| test_seq4_fails | not portable | `#[verifier::ext_equal]` struct with `closed spec fn spec_index` | n/a |
| test_std_specs_option_ext_eq | ported | expect ok, got ok | yes |
| heuristic_assert_by | not portable | `#[verifier::auto_ext_equal(assert_by)]` attribute variants; spec `Seq::push/drop_last` | n/a |
| heuristic_calc | not portable | `calc!` macro and `auto_ext_equal(assert_by)` | n/a |
| heuristic_invariant | not portable | `auto_ext_equal(invariant)` attribute, `Ghost<Seq<int>>` parameters | n/a |
| heuristic_ensures | not portable | `auto_ext_equal(ensures)` attribute on functions and trait impls | n/a |

# match.rs

Ports of `verus/source/rust_verify_test/tests/match.rs`. 57 cases: 28 ported, 29 not portable; 12/28 ported verdicts match Verus.

| case | status | reason or notes | verdict match |
|---|---|---|---|
| test1 | ported | `enum Maybe<A> { None, Some(A) }` -> `Optional`; match expressions become match statements that assign the result variable in every arm. | yes (ok) |
| test1_fails | ported | `enum Maybe<A> { None, Some(A) }` -> `Optional`; match expressions become match statements that assign the result variable in every arm. | yes (fail 1) |
| test2 | not portable | recursive `enum List { Nil, Cons(A, Box<List<A>>) }` (no recursive Variant/struct in Mojo 1.2 without pointers) | n/a |
| test2_struct | not portable | recursive enum with `Box` | n/a |
| test2_fails | not portable | recursive enum with `Box` | n/a |
| test2_unreached | ported | `enum Hand { Left, Right }` -> a struct with a tag (`@wf`: 0 = Left, 1 = Right); matching the enum is matching the tag. `vstd::pervasive::unreached()` (requires false) -> `abort()`.; GAP (missing feature): `from std.os import abort` rejected (only modeled std imports); `abort()` as an unreachable marker is not modeled | no (expect ok, got translate failure) |
| test2_unreached_fail | ported | `enum Hand { Left, Right }` -> a struct with a tag (`@wf`: 0 = Left, 1 = Right); matching the enum is matching the tag. `vstd::pervasive::unreached()` (requires false) -> `abort()`.; GAP (missing feature): `abort()` / `std.os` import (as test2_unreached) | no (expect fail 1, got translate failure) |
| test3 | ported | `enum Pair<A, B> { Pair(A, B) }` (one variant) is a struct; the irrefutable `let` pattern becomes a one-case `match` with a struct pattern (`mut y` -> `var y`).; GAP (missing feature): struct patterns in `match` (`case Pair[Bool, Bool](a=var y, b=z):`) unsupported | no (expect ok, got translate failure) |
| test3_enum_struct | ported | `enum Pair<A, B> { Pair { a: A, b: B } }` (one variant) is a struct; the irrefutable `let` pattern becomes a one-case `match` with a struct pattern (`mut y` -> `var y`).; GAP (missing feature): struct patterns in `match` | no (expect ok, got translate failure) |
| test3_struct | ported | `struct Pair<A, B> { a: A, b: B }`; the irrefutable `let` pattern becomes a one-case `match` with a struct pattern (`mut y` -> `var y`).; GAP (missing feature): struct patterns in `match` | no (expect ok, got translate failure) |
| test3_tuple_struct | ported | `struct Pair<A, B>(A, B)` -> a struct with fields `a`, `b`; the irrefutable `let` pattern becomes a one-case `match` with a struct pattern (`mut y` -> `var y`).; GAP (missing feature): struct patterns in `match` | no (expect ok, got translate failure) |
| test3_struct_dots | ported | `let Pair { b: z, .. } = ...` -> a one-case `match` with a partial struct pattern.; GAP (missing feature): (partial) struct patterns in `match` | no (expect ok, got translate failure) |
| test3_struct_dots_fail | ported | `let Pair { b: z, .. } = ...` -> a one-case `match` with a partial struct pattern.; GAP (missing feature): (partial) struct patterns in `match` | no (expect fail 1, got translate failure) |
| test3b | ported | `enum Pair<A, B> { Pair(A, B) }` (one variant) is a struct; the irrefutable `let` pattern becomes a one-case `match` with a struct pattern (`mut y` -> `var y`).; GAP (missing feature): struct patterns in `match` | no (expect ok, got translate failure) |
| test3_fails | ported | `enum Pair<A, B> { Pair(A, B) }` (one variant) is a struct; the irrefutable `let` pattern becomes a one-case `match` with a struct pattern (`mut y` -> `var y`).; GAP (missing feature): struct patterns in `match` | no (expect fail 1, got translate failure) |
| test3_fails2 | ported | `enum Pair<A, B> { Pair(A, B) }` (one variant) is a struct; the irrefutable `let` pattern becomes a one-case `match` with a struct pattern (`mut y` -> `var y`).; GAP (missing feature): struct patterns in `match` | no (expect fail 1, got translate failure) |
| test3_fails3 | ported | `enum Pair<A, B> { Pair(A, B) }` (one variant) is a struct; the irrefutable `let` pattern becomes a one-case `match` with a struct pattern (`mut y` -> `var y`).; GAP (missing feature): struct patterns in `match` | no (expect fail 1, got translate failure) |
| test4 | ported |  | yes (ok) |
| test4b | ported |  | yes (ok) |
| test4_fails | ported |  | yes (fail 1) |
| test4_fails2 | ported |  | yes (fail 1) |
| test4_fails3 | ported |  | yes (fail 1) |
| test5 | ported | `equal(z, t.2)` on a generic `A` -> `==` in specs; the irrefutable `let (x, y, z) = t` becomes a one-case `match` with a tuple pattern (Mojo cannot destructure a non-ImplicitlyCopyable element with `var`).; GAP (missing feature): tuple patterns in `match` (`case (x, y, z):`); also the generic fn is uninstantiated (monomorphization) | no (expect ok, got translate failure) |
| test5_fails | ported | `equal(z, t.2)` on a generic `A` -> `==` in specs; the irrefutable `let (x, y, z) = t` becomes a one-case `match` with a tuple pattern (Mojo cannot destructure a non-ImplicitlyCopyable element with `var`).; GAP (missing feature): tuple patterns in `match`; and an uninstantiated generic fn would not be checked at all (monomorphization) | no (expect fail 1, got translate failure) |
| test_if_let1 | ported | `enum E { X(u64), Y(bool) }` -> `Variant[UInt64, Bool]`; `if let E::X(u) = e` -> `if e.isa[UInt64]()` with `u = e[UInt64]`; `e: &E` -> an immutable argument. | yes (ok) |
| test_if_let1_fails | ported | `enum E { X(u64), Y(bool) }` -> `Variant[UInt64, Bool]`; `if let E::X(u) = e` -> `if e.isa[UInt64]()` with `u = e[UInt64]`; `e: &E` -> an immutable argument. | yes (fail 1) |
| test_if_let2 | ported | `enum E { X(u64) }` -> `Variant[UInt64]`; `if let E::X(u) = e` -> `if e.isa[UInt64]()` with `u = e[UInt64]`. | yes (ok) |
| test_if_let2_fails1 | ported | `enum E { X(u64), Y(bool) }` -> `Variant[UInt64, Bool]`; `if let E::X(u) = e` -> `if e.isa[UInt64]()` with `u = e[UInt64]`; `e: &E` -> an immutable argument. | yes (fail 1) |
| test_if_let2_fails2 | ported | `enum E { X(u64), Y(bool) }` -> `Variant[UInt64, Bool]`; `if let E::X(u) = e` -> `if e.isa[UInt64]()` with `u = e[UInt64]`; `e: &E` -> an immutable argument. | yes (fail 1) |
| test_or_patterns | not portable | enums repeating payload types (`Bar(u64) | Qux(u64)`), recursive `Box<Path>` enums, or-patterns binding across variants; Variant has no patterns | n/a |
| match_single_arm_issue_444 | not portable | matching a fieldless single-variant enum `A::B` (Mojo has no user enums with patterns, only the undocumented internal `__enum`) | n/a |
| match_arm_returns_poly_issue_523 | not portable | user `Option` enum plus an `external_body` generic `unreached<A>() -> A` | n/a |
| dot_dot_patterns | not portable | `..` rest patterns in tuple and tuple-variant patterns (Mojo tuple patterns have no rest element) | n/a |
| at_patterns | not portable | `y @ Some(z)` inside enum `Foo` or-patterns across Variant members (Variant has no patterns) | n/a |
| const_and_literals | ported | Constant patterns `I =>` -> value patterns `case == I:`; negative literal patterns -> `case == -16:` (Mojo rejects `case -16:`); match expressions in spec fns -> match statements with `return`s.; GAP (missing feature): `match` in `@spec` functions ("only return/if/var"); value patterns `case == I:` also unsupported in exec match | no (expect ok, got translate failure) |
| const_wrong_mode | not portable | `spec const` mode error | n/a |
| matching_literal_arms_get_checked | not portable | tracked values / Rust move checking | n/a |
| matching_const_arms_get_checked | not portable | tracked values / Rust move checking | n/a |
| const_pattern_gets_wf_checked | not portable | `#[verifier::external]` const | n/a |
| pattern_ranges | not portable | range patterns (`3..=5`); Mojo 1.2 has no range patterns | n/a |
| pattern_ranges_unsuffixed_literals_issue2850 | not portable | range patterns | n/a |
| pattern_ranges_bad_range | not portable | range patterns (Rust error) | n/a |
| pattern_ranges_bad_range_closure | not portable | range patterns in a spec closure (Rust error) | n/a |
| pattern_ranges_const_mode_error | not portable | `spec const` in range patterns | n/a |
| pattern_has_both_or_pat_and_if_guard_issue1208 | not portable | verdict is a Verus implementation limitation (or-pattern + guard unsupported), not a property of the program; Mojo accepts the construct | n/a |
| pattern_with_no_initializer | not portable | patterns in uninitialized `let` declarations (Rust-specific) | n/a |
| or_pattern_1_disjunct_issue1588 | not portable | leading-`|` syntax on a fieldless enum (Rust syntax test) | n/a |
| non_exhaustive_spec_ranges | not portable | Rust exhaustiveness error (Mojo only warns) with range patterns | n/a |
| non_exhaustive_spec_ranges_nested | not portable | Rust exhaustiveness error with range patterns | n/a |
| non_exhaustive_in_closure | not portable | Rust exhaustiveness error in a spec closure | n/a |
| refut_let | not portable | Rust refutable-`let` error | n/a |
| int_intrinsic_consts_in_patterns | not portable | uses range patterns (`isize::MIN .. isize::MAX`) in `example9`/`s2` and `usize::BITS` | n/a |
| assoc_consts_in_patterns | ported | Associated const patterns -> value patterns `case == X.SOME_CONST:`.; GAP (missing feature): value pattern `case == X.SOME_CONST:` ("not a supported comptime integer expression"), and `match` in `@spec` | no (expect ok, got translate failure) |
| let_decl_with_uninhabited_ghost_field_issue1764 | not portable | tracked enums, ghost fields, `Infallible` | n/a |
| match_with_uninhabited_ghost_field_issue1764 | not portable | tracked enums, ghost fields, `Infallible` | n/a |
| ref_patterns | not portable | `&y` / `&mut y` reference patterns | n/a |
| float_patterns | not portable | float constant patterns rejected by Verus (float equality in patterns); mojo2verus floats are opaque | n/a |

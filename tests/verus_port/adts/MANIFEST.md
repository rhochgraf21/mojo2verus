# adts.rs

Ports of `verus/source/rust_verify_test/tests/adts.rs`. 112 cases: 61 ported, 51 not portable; 47/61 ported verdicts match Verus.

| case | status | reason or notes | verdict match |
|---|---|---|---|
| test_struct_1 | ported | Rust `int` fields/params of the exec structs -> `Int` (Mojo structs cannot hold spec `int`s); the `mod M` with a private `Car` is omitted (Mojo has no inline modules). | yes (fail 1) |
| test_struct_2 | ported | Rust `int` fields/params of the exec structs -> `Int` (Mojo structs cannot hold spec `int`s); the `mod M` with a private `Car` is omitted (Mojo has no inline modules). | yes (fail 1) |
| test_struct_3 | ported | Rust `int` fields/params of the exec structs -> `Int` (Mojo structs cannot hold spec `int`s); the `mod M` with a private `Car` is omitted (Mojo has no inline modules). | yes (fail 1) |
| test_struct_4 | ported | Rust `int` fields/params of the exec structs -> `Int` (Mojo structs cannot hold spec `int`s); the `mod M` with a private `Car` is omitted (Mojo has no inline modules). | yes (ok) |
| test_enum_1 | ported | Rust `int` fields/params of the exec structs -> `Int` (Mojo structs cannot hold spec `int`s); the `mod M` with a private `Car` is omitted (Mojo has no inline modules). `enum Vehicle { Car(Car), Train(bool) }` -> `Variant[Car, Bool]`. | yes (ok) |
| test_enum_struct | ported | `enum Thing { One { a: int }, Two(int) }` -> `Variant[One, Int]` with a struct `One` for the named-field variant (distinct payload types); `int` -> `Int` (exec). | yes (ok) |
| test_enum_unit | ported | `enum AB { A, B(nat) }` -> `Variant[A, UInt]` (unit variant as an empty struct; `nat` payload -> `UInt`). | yes (ok) |
| test_struct_u8 | ported | Rust `int` fields/params of the exec structs -> `Int` (Mojo structs cannot hold spec `int`s); the `mod M` with a private `Car` is omitted (Mojo has no inline modules). | yes (ok) |
| test_struct_u8n | ported | Rust `int` fields/params of the exec structs -> `Int` (Mojo structs cannot hold spec `int`s); the `mod M` with a private `Car` is omitted (Mojo has no inline modules). | yes (fail 1) |
| test_struct_int | ported | Rust `int` fields/params of the exec structs -> `Int` (Mojo structs cannot hold spec `int`s); the `mod M` with a private `Car` is omitted (Mojo has no inline modules). | yes (fail 1) |
| test_update1 | ported | Mojo has no struct update syntax: `S2 { v: 23, .. s2 }` -> `S2(u=s2.u, v=23)`, with the base evaluated once. | yes (ok) |
| test_update2 | ported | Mojo has no struct update syntax: `S2 { v: 23, .. s2 }` -> `S2(u=s2.u, v=23)`, with the base evaluated once. | yes (ok) |
| test_update2_fails | ported | Mojo has no struct update syntax: `S2 { v: 23, .. s2 }` -> `S2(u=s2.u, v=23)`, with the base evaluated once. `g` has no ensures, but mojo2verus gives pure functions a spec twin; see MANIFEST.; GAP (design: spec twins P30): `g()` has no ensures in Verus, but mojo2verus gives pure functions an automatic spec twin, so `s3.u == 100` is provable (ok instead of fail 1) | no (expect fail 1, got ok) |
| test_spec_adt_ctor | not portable | `#[verifier::spec]` struct (Rust type error) | n/a |
| test_enum_adt_mod | not portable | inline modules; `enum E { A { a: u64 }, B(u64) }` inside `mod` | n/a |
| test_mut_complex_arg | ported |  | yes (ok) |
| test_no_empty_enums | not portable | empty enum declaration error | n/a |
| test_well_founded1 | not portable | recursive enums (well-foundedness check) | n/a |
| test_well_founded2 | not portable | recursive enums (well-foundedness check) | n/a |
| test_well_founded3 | not portable | mutually recursive enums | n/a |
| test_well_founded4 | not portable | recursive enum through a tuple | n/a |
| test_well_field_unbox | not portable | `Box<B>`, `&Box<B>`, `Box<&B>` auto-deref | n/a |
| test_is_variant_pass | ported | `#[is_variant] enum Maybe<T> { Some(T), None }` -> `Optional[T]`; `is_Some()` -> `is not None`, `get_Some_0()` -> `.value()`. | yes (ok) |
| test_is_variant_illegal | not portable | `#[verifier(is_variant)]` attribute misuse | n/a |
| test_builtin_is_variant_invalid | not portable | `verus_builtin::is_variant` with a string variant name | n/a |
| test_builtin_get_variant_field_invalid_1 | not portable | `verus_builtin::get_variant_field` internals | n/a |
| test_builtin_get_variant_field_invalid_2 | not portable | `verus_builtin::get_variant_field` internals | n/a |
| test_builtin_get_variant_field_invalid_3 | not portable | `get_variant_field` on a tracked value (mode error) | n/a |
| test_is_variant_not_enum | not portable | `#[is_variant]` on a struct (attribute error) | n/a |
| test_is_variant_get_1 | ported | `#[is_variant] enum Maybe<T> { Some(T), None }` -> `Optional[T]`; `is_Some()` -> `is not None`, `get_Some_0()` -> `.value()`. | yes (ok) |
| test_is_variant_get_2 | ported | `#[is_variant] enum Maybe<T> { Some(T), None }` -> `Optional[T]`; `is_Some()` -> `is not None`, `get_Some_0()` -> `.value()`. `if let Maybe::Some(a) = v` -> `if v:` with `a = v.value()`; `unreached()` -> `abort()`.; GAP (missing feature): `from std.os import abort` / `abort()` not supported | no (expect ok, got translate failure) |
| test_is_variant_get_fail | ported | `#[is_variant] enum Maybe<T> { Some(T), None }` -> `Optional[T]`; `is_Some()` -> `is not None`, `get_Some_0()` -> `.value()`. `m->0` (an unchecked spec projection) -> `m.value()` in specs; `unreached()` -> `abort()`.; GAP (missing feature): `from std.os import abort` / `abort()` not supported | no (expect fail 1, got translate failure) |
| test_is_variant_get_named_field | ported | `enum Res<T> { Ok { t: T }, Err { v: u64 } }` (only used at `T = bool`) -> `Variant[ResOk[Bool], ResErr]` (one struct per named-field variant); `match` arms -> `isa` tests (Variant has no patterns). | yes (ok) |
| test_is_variant_no_field | not portable | Rust error for a nonexistent generated `get_Some_1` method | n/a |
| test_regression_tuple_1 | ported | Tuple struct `B(bool)` -> a struct with one field `f0`. | yes (ok) |
| test_enum_field_visibility | ported | `enum E { One(u64), Two(u64) }` repeats a payload type, so it is a struct with a tag and the shared payload; `is_One()` -> `tag == E.ONE`, `get_One_0()` -> `f0`. | yes (ok) |
| test_spec | not portable | `Ghost<int>` field and user `Copy`/`Clone` impls | n/a |
| test_spec_fails | not portable | `Ghost<int>` field | n/a |
| test_field_update_1_pass | ported |  | yes (ok) |
| test_field_update_1_fail | ported |  | yes (fail 1) |
| test_field_update_1_call_pass | ported |  | yes (ok) |
| test_field_update_poly_pass | ported |  | yes (ok) |
| test_field_update_2_pass | ported |  | yes (ok) |
| test_field_update_2_fails | ported |  | yes (fail 1) |
| test_field_update_param_1_pass | ported | `&mut T` -> a `mut` argument (`old(t)` / final `t`); struct update `..*old(t)` -> the remaining fields written out from `old(t)`; the `as usize` / `as i32` casts are in range by the requires.; GAP (translator bug): whole-struct `mut` argument in `@ensures` emits `final(t) == T {...}` (`&mut T` vs `T`; needs `*final(t)`) | no (expect ok, got verus failure) |
| test_field_update_param_1_fail | ported | `&mut T` -> a `mut` argument (`old(t)` / final `t`); struct update `..*old(t)` -> the remaining fields written out from `old(t)`; the `as usize` / `as i32` casts are in range by the requires.; GAP (translator bug): `final(t)` not dereferenced in `@ensures` (as param_1_pass) | no (expect fail 1, got verus failure) |
| test_field_update_param_2_pass | ported | `&mut T` -> a `mut` argument (`old(t)` / final `t`); struct update `..*old(t)` -> the remaining fields written out from `old(t)`; the `as usize` / `as i32` casts are in range by the requires.; GAP (translator bug): `final(t)` not dereferenced in `@ensures` | no (expect ok, got verus failure) |
| test_field_update_param_mut_ref_pass | ported | `&mut T` -> a `mut` argument (`old(t)` / final `t`); struct update `..*old(t)` -> the remaining fields written out from `old(t)`; the `as usize` / `as i32` casts are in range by the requires. `foo(&mut t.s, 0)` -> `foo(t.s, 0)`.; GAP (translator bug): `final(s)` not dereferenced in `@ensures` | no (expect ok, got verus failure) |
| test_field_update_mode_fail_1 | not portable | `#[ignore]`d upstream; `Ghost<S>` mode error | n/a |
| test_field_update_mode_fail_2 | not portable | `#[ignore]`d upstream; `Ghost<T>` mode error | n/a |
| test_field_update_field_mode_pass_1 | not portable | ghost/tracked field modes | n/a |
| test_field_mut_update_field_mode_pass_1 | not portable | ghost/tracked field modes | n/a |
| test_match_exhaustiveness_regression_127 | not portable | Rust exhaustiveness error (Mojo only warns) | n/a |
| test_match_empty_branch | not portable | `Ghost<S>` and a `proof { }` block matching a fieldless enum | n/a |
| test_if_is_variant_regression_125 | not portable | `#[ignore]`d upstream; `vstd::option` with spec `int` | n/a |
| test_if_is_variant_underscore_in_name_regression | ported | `enum Has_Underscores { More_Underscores, A_Couple_More(nat) }` -> `Variant[More_Underscores, UInt]` (unit variant as an empty struct, `nat` -> `UInt`); the `match` in `requires` -> a conditional expression. | yes (ok) |
| type_alias_basic | ported | `type Y<T> = Bar<T>` -> `comptime Y[T: ...] = Bar[T]`; `equal(a, b)` -> `==` in specs.; GAP (missing feature): parametric alias `comptime Y[T: ...] = Bar[T]` ("unsupported: comptime declaration form") | no (expect ok, got translate failure) |
| is_variant_with_attribute_regression_480 | not portable | `#[is_variant]` + `reject_recursive_types` attribute test | n/a |
| resolve_ctors_for_struct_syntax | ported | Irrefutable `let Ani { num_legs } = y` -> a one-case `match` with a struct pattern; `enum Direction { Left{}, Right{} }` -> `Variant[Left, Right]` of empty structs (matched with `isa`); `impl Direction { fn new() }` -> a free function (a Variant alias has no methods).; GAP (missing feature): struct patterns in `match` (`case Ani(num_legs=num_legs):`) | no (expect ok, got translate failure) |
| resolve_ctors_for_function_syntax | ported | Tuple struct `Animal(u8)` -> a struct with field `f0`; `enum Direction { Left(u8), Right(u8) }` repeats its payload type, so each variant is a one-field struct inside `Variant[Left, Right]` (matched with `isa`); `impl Direction { fn new() }` -> a free function.; GAP (missing feature): struct patterns in `match` | no (expect ok, got translate failure) |
| resolve_ctors_for_unit_syntax | ported | Unit struct `Animal` -> an empty struct; `let Self = y` -> a one-case `match`; `enum Direction { Left, Right }` -> `Variant[Left, Right]` of empty structs (matched with `isa`).; GAP (missing feature): struct patterns in `match` (`case Self():`) | no (expect fail 1, got translate failure) |
| is_syntax_pass | ported | `enum ThisOrThat { This(nat), That { v: int } }` -> `Variant[UInt, That]` (`nat` -> `UInt`, the named-field variant -> struct `That` with `v: Int`); `t is This` -> `t.isa[UInt]()`, `t !is This` -> `not t.isa[UInt]()`; `match` arms -> `isa` tests (Variant has no patterns). | yes (ok) |
| is_syntax_valid_fail | ported | `enum ThisOrThat { This(nat), That { v: int } }` -> `Variant[UInt, That]` (`nat` -> `UInt`, the named-field variant -> struct `That` with `v: Int`); `t is This` -> `t.isa[UInt]()`, `t !is This` -> `not t.isa[UInt]()`; `match` arms -> `isa` tests (Variant has no patterns). | yes (fail 1) |
| is_syntax_invalid | not portable | Verus `is` syntax error for an unknown variant | n/a |
| is_syntax_precedence | ported | `enum ThisOrThat { This(nat), That { v: int } }` -> `Variant[UInt, That]` (`nat` -> `UInt`, the named-field variant -> struct `That` with `v: Int`); `t is This` -> `t.isa[UInt]()`, `t !is This` -> `not t.isa[UInt]()`; `match` arms -> `isa` tests (Variant has no patterns). | yes (ok) |
| is_syntax_implies | ported | `enum ThisOrThat { This(nat), That { v: int } }` -> `Variant[UInt, That]` (`nat` -> `UInt`, the named-field variant -> struct `That` with `v: Int`); `t is This` -> `t.isa[UInt]()`, `t !is This` -> `not t.isa[UInt]()`; `match` arms -> `isa` tests (Variant has no patterns). | yes (ok) |
| isnot_syntax_pass | ported | `enum ThisOrThat { This(nat), That { v: int } }` -> `Variant[UInt, That]` (`nat` -> `UInt`, the named-field variant -> struct `That` with `v: Int`); `t is This` -> `t.isa[UInt]()`, `t !is This` -> `not t.isa[UInt]()`; `match` arms -> `isa` tests (Variant has no patterns). | yes (ok) |
| isnot_syntax_valid_fail | ported | `enum ThisOrThat { This(nat), That { v: int } }` -> `Variant[UInt, That]` (`nat` -> `UInt`, the named-field variant -> struct `That` with `v: Int`); `t is This` -> `t.isa[UInt]()`, `t !is This` -> `not t.isa[UInt]()`; `match` arms -> `isa` tests (Variant has no patterns). | yes (fail 1) |
| isnot_syntax_invalid | not portable | Verus `!is` syntax error for an unknown variant | n/a |
| isnot_syntax_precedence | ported | `enum ThisOrThat { This(nat), That { v: int } }` -> `Variant[UInt, That]` (`nat` -> `UInt`, the named-field variant -> struct `That` with `v: Int`); `t is This` -> `t.isa[UInt]()`, `t !is This` -> `not t.isa[UInt]()`; `match` arms -> `isa` tests (Variant has no patterns). | yes (ok) |
| isnot_syntax_implies | ported | `enum ThisOrThat { This(nat), That { v: int } }` -> `Variant[UInt, That]` (`nat` -> `UInt`, the named-field variant -> struct `That` with `v: Int`); `t is This` -> `t.isa[UInt]()`, `t !is This` -> `not t.isa[UInt]()`; `match` arms -> `isa` tests (Variant has no patterns). | yes (ok) |
| isnot_syntax_is_has_soft_keyword | not portable | Verus soft keywords `is`/`has` as identifiers (`is` is a Mojo keyword) | n/a |
| isnot_syntax_no_space | not portable | Verus `! is` parse error | n/a |
| has_syntax_works | not portable | Verus `has` / `!has` syntax for `spec_has` | n/a |
| hasnot_syntax_no_space | not portable | Verus `! has` parse error | n/a |
| hasnot_syntax_precedence | not portable | Verus `!has` precedence | n/a |
| struct_syntax_with_numeric_field_names | not portable | Rust numeric field names in struct syntax (`Foo::Bar { 1: 30, 0: 20 }`) | n/a |
| get_syntax_1 | ported | `enum ThisOrThat { This(nat), That { v: int } }` -> `Variant[UInt, That]` (`nat` -> `UInt`, the named-field variant -> struct `That` with `v: Int`); `t is This` -> `t.isa[UInt]()`, `t !is This` -> `not t.isa[UInt]()`; `match` arms -> `isa` tests (Variant has no patterns). `t->v` -> `t[That].v`. | yes (ok) |
| get_syntax_2_pass | ported | `tracked enum S<T> { This(T), That { v: int }, Other { t: T } }` at `T = nat` -> `Variant[UInt, That, Other[UInt]]` (`nat` -> `UInt`, one struct per named-field variant); `t->0` -> `t[UInt]`, `t->v` -> `t[That].v`. | yes (ok) |
| get_syntax_2_fail | ported | `tracked enum S<T> { This(T), That { v: int }, Other { t: T } }` at `T = nat` -> `Variant[UInt, That, Other[UInt]]` (`nat` -> `UInt`, one struct per named-field variant); `t->0` -> `t[UInt]`, `t->v` -> `t[That].v`. | yes (fail 1) |
| get_syntax_3_fail_1 | not portable | Verus `->v` ambiguity error | n/a |
| get_syntax_3_fail_2 | not portable | Verus `->0` ambiguity error | n/a |
| get_syntax_3_fail_3 | not portable | Verus `->v` ambiguity error | n/a |
| get_syntax_3_fail_4 | not portable | Verus `->v` inconsistent field types (Rust error) | n/a |
| get_syntax_3_fail_5 | not portable | Verus `->v` inconsistent field types (Rust error) | n/a |
| matches_syntax_1_pass | ported | `tracked enum S { This(nat), That { v: int }, Other { v: int } }` -> `Variant[UInt, That, Other]`; `t matches S::That { v: a } ==> P(a)` -> `implies(t.isa[That](), P(t[That].v))`; `match` arms -> `isa` tests. | yes (ok) |
| matches_syntax_1_fails | ported | `tracked enum S { This(nat), That { v: int }, Other { v: int } }` -> `Variant[UInt, That, Other]`; `t matches S::That { v: a } ==> P(a)` -> `implies(t.isa[That](), P(t[That].v))`; `match` arms -> `isa` tests. | yes (fail 1) |
| matches_syntax_2 | ported | `tracked enum S { This(nat), That { v: int }, Other { v: int } }` -> `Variant[UInt, That, Other]`; `t matches S::That { v: a } ==> P(a)` -> `implies(t.isa[That](), P(t[That].v))`; `match` arms -> `isa` tests. | yes (ok) |
| matches_syntax_3 | ported | `tracked enum S { This(nat), That { v: int }, Other { v: int } }` -> `Variant[UInt, That, Other]`; `t matches S::That { v: a } ==> P(a)` -> `implies(t.isa[That](), P(t[That].v))`; `match` arms -> `isa` tests. The `match` expression in the assert -> a conditional expression. | yes (ok) |
| matches_syntax_4 | ported | `tracked enum S { This(nat), That { v: int }, Other { v: int } }` -> `Variant[UInt, That, Other]`; `t matches S::That { v: a } ==> P(a)` -> `implies(t.isa[That](), P(t[That].v))`; `match` arms -> `isa` tests. The `match` expression in the assert -> a conditional expression. | yes (ok) |
| matches_syntax_precedence_1 | ported | `enum A { A1 { v: nat }, A2 { v: nat } }` -> `Variant[A1, A2]`, `enum B { B1(A), B2 { a: A } }` -> `Variant[A, B2]` (`nat` -> `UInt`); `matches` -> `isa` + payload access; nested patterns -> nested `isa` tests. | yes (ok) |
| matches_syntax_precedence_2 | ported | `enum A { A1 { v: nat }, A2 { v: nat } }` -> `Variant[A1, A2]`, `enum B { B1(A), B2 { a: A } }` -> `Variant[A, B2]` (`nat` -> `UInt`); `matches` -> `isa` + payload access; nested patterns -> nested `isa` tests. | yes (ok) |
| matches_syntax_precedence_3 | not portable | precedence of Verus `matches` vs `==>`/`<==>` (syntax test) | n/a |
| matches_syntax_assoc_1 | ported | `enum A { A1 { v: nat }, A2 { v: nat } }` -> `Variant[A1, A2]`, `enum B { B1(A), B2 { a: A } }` -> `Variant[A, B2]` (`nat` -> `UInt`); `matches` -> `isa` + payload access; nested patterns -> nested `isa` tests. | yes (ok) |
| matches_syntax_assoc_fail_1 | not portable | scope of `matches` bindings (Rust error) | n/a |
| matches_syntax_precedence_4a | not portable | `matches` precedence error (syntax test) | n/a |
| matches_syntax_precedence_4b | not portable | `matches` precedence error (syntax test) | n/a |
| matches_syntax_precedence_5 | not portable | `matches` precedence error (syntax test) | n/a |
| matches_syntax_precedence_6 | not portable | `matches` precedence error (syntax test) | n/a |
| matches_syntax_precedence_nonsensical_1 | not portable | `matches` precedence error (syntax test) | n/a |
| matches_syntax_precedence_nonsensical_2 | not portable | `matches` precedence error (syntax test) | n/a |
| matches_syntax_precedence_10 | not portable | precedence of Verus `matches` with `&&`/`||`/`==>` (syntax test) | n/a |
| parsing_fail_1 | not portable | `&&&` / `matches` parse error | n/a |
| field_of_unencoded_struct_in_impl_regression_881_1008 | not portable | inline modules and private fields | n/a |
| field_of_unencoded_struct_in_impl_regression_578 | not portable | inline modules and private fields | n/a |
| test_arrow_with_variant | ported | `enum E<T> { One { t: T }, Two { t: T }, Three(T) }` at `T = u64` -> `Variant[One[UInt64], Two[UInt64], UInt64]`; `e->One_t` -> `e[One[UInt64]].t`; `match` arms -> `isa` tests. | yes (ok) |
| test_mut_ref_fields_generic_adt_nested | ported | `&mut t.a.j` -> passing the field to a `mut` argument; `==` on structs in specs is structural. | yes (fail 2) |
| test_tuple_fields | ported | `a.0 = 19` -> `a[0] = 19`; `&mut p.0` -> passing the element to a `mut` argument. The shadowed `&mut` parameter of `test_local_requires_fail` is renamed `p0` (Mojo has no shadowing of arguments).; GAP (missing feature): tuple element assignment `a[0] = 19` ("subscript assignment on Tuple"); `mut` tuple element arguments likely too | no (expect fail 5, got translate failure) |
| test_field_update_tuple_path | ported | GAP (missing feature): assignment through a tuple element field `y[0].x.i = 10` ("unsupported assignment target") | no (expect ok, got translate failure) |
| test_is_panic_regression_1380 | not portable | Verus `is` parse error | n/a |
| struct_brace_syntax_with_associated_type_issue1761 | ported | Associated `type Output` -> trait `comptime Output: Copyable`; `Self::Output {}` -> `Self.Output()`.; GAP (translator bug): spec twin of a `@staticmethod` referenced as free fn `m2v_spec_execute` -> rustc E0425 | no (expect ok, got verus failure) |
| trigger_on_unchanged_fields | ported | `Vec<usize>` -> `List[UInt]`; `&mut S` -> `mut s: S`; `foo(&mut s.x2)` -> `foo(s.x2)`. | yes (ok) |

# impl.rs

Ports of `verus/source/rust_verify_test/tests/impl.rs`. 16 cases: 8 ported, 8 not portable; 1/8 ported verdicts match Verus.

| case | status | reason or notes | verdict match |
|---|---|---|---|
| test_impl_1 | ported | `closed spec fn` -> `@spec` method (Mojo has no visibility); `b: &Bike` -> an immutable argument.; GAP (translator bug): spec method call on a by-value (`var`) receiver emits `Bike::is_hard_tail(b)` instead of `(&b)` -> rustc E0308 | no (expect ok, got verus failure) |
| test_impl_no_self | ported | GAP (translator bug): spec twin of a `@staticmethod` referenced as free fn `m2v_spec_new` -> rustc E0425 | no (expect ok, got verus failure) |
| test_impl_no_self_fail_pub_private | not portable | Rust visibility error (Mojo has no visibility) | n/a |
| test_impl_mod_1 | not portable | inline modules and pub/open visibility across modules (Mojo modules are files) | n/a |
| test_impl_mod_priv_field | not portable | inline modules and private fields (Mojo has no visibility) | n/a |
| test_impl_generic_pass | ported | GAP (translator bug): spec method on a ghost local passes the value instead of a reference (`Wrapper__int::take(w)`); also struct parameters are not inferred from constructor args (`Wrapper(a)` needs `Wrapper[int](a)`) | no (expect ok, got verus failure) |
| test_impl_generic_fail | ported | GAP (translator bug): same as test_impl_generic_pass (spec method receiver passed by value) | no (expect fail 1, got verus failure) |
| test_impl_generic_param | ported | GAP (translator bugs): spec method receiver by value; `Int32(12)` argument in spec emitted as `12int` for an `i32` parameter; method parameter `B` not inferred (needs `take[Int32]`) | no (expect ok, got verus failure) |
| test_impl_with_self | ported | GAP (translator bug): `@spec def id(self) -> Self: return self` emits `&self` returned as `Bike` (needs `*self`) | no (expect ok, got verus failure) |
| test_illegal_trait_impl | not portable | external trait / exec-mode check for spec trait method | n/a |
| test_illegal_trait_impl_2 | not portable | `std::ops::Index` impl with a spec-mode parameter | n/a |
| test_generic_struct | ported | `template_get_v(self)` consumes `self` in Rust; the port takes `var self` and moves the field out.; GAP (missing feature): `c3^.template_get_v()` (calling a `var self` method on a moved value) unsupported ("token `.`"); also `TemplateCar[UInt64].template_new(...)` static call on a parameterized struct -> "unknown name `TemplateCar`" | no (expect ok, got translate failure) |
| test_erased_assoc_type_param | not portable | `#[ignore]`d upstream; `Ghost<F>` and `f.requires(...)` on a Ghost closure | n/a |
| test_resolve_self_ty | ported | Methods taking `self` by value -> `var self`; `equal(self, s)` -> `==` in specs (structural). | yes (ok) |
| unsafe_impl_fail_send | not portable | `unsafe impl Send` (Rust auto traits) | n/a |
| unsafe_impl_fail_sync | not portable | `unsafe impl Sync` (Rust auto traits) | n/a |

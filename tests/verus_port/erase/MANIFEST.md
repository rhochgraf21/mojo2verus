# erase.rs

6 cases: 2 ported, 4 not portable; 1/2 ported verdicts match Verus.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_regression_78 | ported | partial: `proof fn f1<T>(t: Ghost<Option<T>>)` omitted (`Ghost<..>`); spec fn `f2` ported. GAP (bug): `var x: Optional[UInt] = None` in a `@spec` body is rejected ("`None` needs an Optional context") despite the annotation | no (expect ok, got translate failure) |
| test_regression_70 | ported | immutable `let v` passed as `&mut` -> an immutable argument passed to a `mut` parameter (Mojo has no immutable `let`); Mojo rejects it as rustc does | yes (reject, at mojo) |
| ghost_stub_cfg_issue3157 | not portable | `#[cfg]`/`#[cfg_attr]`/`#[test]` on ghost items, inline modules | n/a |
| private_broadcast_group_preserves_binding_pattern_issue3157 | not portable | `broadcast group` shadowing a constant pattern | n/a |
| ghost_stub_preserves_attrs_issue3157 | not portable | lint attributes / `cfg_attr` on erased ghost items | n/a |
| ghost_stub_malformed_cfg_attr_issue3157 | not portable | malformed `cfg_attr` (Rust attribute parsing) | n/a |

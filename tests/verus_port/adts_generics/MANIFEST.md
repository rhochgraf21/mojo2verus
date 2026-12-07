# adts_generics.rs

Ports of `verus/source/rust_verify_test/tests/adts_generics.rs`. 13 cases: 8 ported, 5 not portable; 7/8 ported verdicts match Verus.

| case | status | reason or notes | verdict match |
|---|---|---|---|
| test_box_unbox_struct | ported |  | yes (ok) |
| test_box_enum | not portable | single-variant generic enum built in an exec fn from a spec `int` (no Mojo exec value of type `int`; `Variant[int]` is not Mojo) | n/a |
| test_generic_adt_eq | ported | note: the translator rejects `Thing(v)` (struct parameters inferred from constructor arguments, which Mojo accepts), so the port spells `Thing[UInt64](v)` | yes (fail 1) |
| test_generic_adt_u8 | ported |  | yes (fail 1) |
| test_refinements1 | ported | GAP (translator bug): generic spec fn `id(y.u)` instantiated at `int` instead of `UInt64` (`id__int(y.u as int)`), losing the u64 range fact | no (expect ok, got verus failure) |
| test_refinements1_fail | ported |  | yes (fail 1) |
| test_refinements2 | ported |  | yes (ok) |
| test_refinements2_fails | ported |  | yes (fail 1) |
| test_out_of_order | ported |  | yes (ok) |
| test_triggers | not portable | struct with a spec `int` field quantified over (`forall|s: S|`); a Mojo struct cannot hold `int` | n/a |
| test_erase1 | not portable | `#[verifier::spec]`/`#[verifier::exec]` field modes | n/a |
| test_erase1_fail | not portable | `#[verifier::spec]`/`#[verifier::exec]` field modes | n/a |
| test_erase2 | not portable | `#[verifier::spec]`/`#[verifier::exec]` field modes | n/a |

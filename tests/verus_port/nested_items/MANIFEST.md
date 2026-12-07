# nested_items.rs

9 cases: 2 ported, 7 not portable; 1/2 ported verdicts match Verus.

Nested `fn`/`const fn` items -> nested `def`s; nested `const C` -> local `comptime C`.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_ignorable_items | not portable | nested `use m::test as test2` of an inline module and a local `macro_rules!` (no Mojo counterpart) | n/a |
| test_attr_syntax_items_without_nested_spec | not portable | `#[verus_spec(..)]` / `proof!` attribute syntax (same content as test_verus_items_without_nested_spec) | n/a |
| test_attr_syntax_items_with_nested_spec | not portable | `#[verus_spec(..)]` attribute syntax (same content as test_verus_items_with_nested_spec) | n/a |
| test_attr_syntax_items_ownership | not portable | `tracked` values in a const block (Rust move error) | n/a |
| test_verus_items_without_nested_spec | ported | GAP (design: automatic spec twins, P30): the nested pure `f2` gets an exact spec twin, so `y == 5` is provable, while Verus knows nothing about the unspecified `f2` | no (expect fail 1, got ok) |
| test_verus_items_with_nested_spec | ported | | yes (ok) |
| test_verus_items_ownership | not portable | `tracked` values in a const block (Rust move error) | n/a |
| test_verus_items_ownership_nested | not portable | nested `tracked` proof fns (Rust move error) | n/a |
| test_ghost_items | not portable | nested `broadcast proof fn` with `broadcast use` | n/a |

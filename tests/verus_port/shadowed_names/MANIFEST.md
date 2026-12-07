# shadowed_names.rs (3 cases, 0 ported)

| case | ported / not portable | reason or notes | verdict match |
|---|---|---|---|
| global_layout_user_panic | not portable | Rust `macro_rules!` shadowing `panic!`, `global layout` (Verus macro hygiene test) | - |
| extern_crate_self_as_core | not portable | `extern crate self as core` (Rust crate renaming) | - |
| extern_crate_self_as_vstd | not portable | `extern crate self as vstd` | - |

# never_type.rs

6 cases: 1 ported, 5 not portable; 0/1 ported verdicts match Verus.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_coercion_not_allowed_in_spec | not portable | `arbitrary::<!>()` in spec code | n/a |
| coercion_in_exec | ported | `-> !` -> Mojo's `Never` return type (valid Mojo 1.2: a `Never` call ends a branch that must return); user `Option<V>` -> `Optional[UInt64]`. GAP (missing): "unsupported type `Never`" | no (expect fail 1, got translate failure) |
| coercion_in_proof_mode | not portable | `tracked` proof values of type `!` | n/a |
| test_spec_never_caught1 | not portable | spec fn returning `!`, `let tracked` | n/a |
| test_spec_never_caught2 | not portable | spec fn returning `!`, `let tracked t: ! = true` (Rust type error) | n/a |
| test_spec_never_caught3 | not portable | spec fn returning `!` bound to a `let ghost` | n/a |

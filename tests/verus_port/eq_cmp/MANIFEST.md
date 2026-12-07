# eq_cmp.rs

5 cases: 0 ported (0 verdicts match), 5 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| eq_cmp1 | not portable | Rust `Ord`/`PartialEq` trait laws (`obeys_cmp`, `eq_spec`, `PartialEqSpecImpl`, broadcast lemmas, `reveal(obeys_cmp_ord)`); no Mojo spec counterpart for trait laws | n/a |
| ord_max_default | not portable | user `PartialOrd`/`Ord` impls with inconsistent `partial_cmp`, `Ord::max` default method, `OrdSpecImpl` | n/a |
| cmp_min_max | not portable | one case mixes int `min`/`max` with generic `T: Ord` cmp-spec laws (`cmp_spec`, `partial_cmp_spec`, `Ordering`) and inconsistent user `Ord` impls; no Mojo counterpart for the trait-law parts | n/a |
| cmp_min_by_max_by | not portable | `core::cmp::min_by`/`max_by` with comparator closures returning `Ordering` (no Mojo counterpart), closure `requires` | n/a |
| cmp_min_by_key_max_by_key | not portable | `min_by_key`/`max_by_key` (no Mojo counterpart) with closure specs | n/a |

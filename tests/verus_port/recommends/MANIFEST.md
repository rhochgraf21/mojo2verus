# recommends.rs

| case | status | reason / notes | verdict match |
|---|---|---|---|
| ensures_forall_recommends_failure | ported | | yes |
| ensures_type_substitutes_issue1566 | not portable | generic traits with uninterp trait spec fns, `matches` patterns, `Seq<u8>` quantifier over trait | n/a |
| no_orphaned_tmp_vars_issue2435 | not portable | tracked struct, closed spec `view`, trait proof fn | n/a |
| get_variant_field_recommends_issue408 | ported | enum as `Variant[UInt32, Bool]`, `f->A_0` as `f[UInt32]` | yes (fails + recommendation note) |
| get_variant_field_method_call_recommends_issue408 | not portable | `#[is_variant]`-generated `get_A_0()` accessor; the Mojo port would be identical to the previous case | n/a |

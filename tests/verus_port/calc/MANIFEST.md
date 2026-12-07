# calc.rs

| case | status | reason / notes | verdict match |
|---|---|---|---|
| calc_basics | not portable | `calc!` macro (relational chain with per-step proof blocks) has no DSL counterpart; also `seq![]` literals and `assert_seqs_equal!` | n/a |
| calc_intermediate_relations | not portable | `calc!` macro | n/a |
| calc_hides_intermediates | not portable | `calc!` macro (tests step-context isolation), `seq![]` literals | n/a |
| calc_keeps_intermediates_distinct | not portable | `calc!` macro, `seq![]` literals | n/a |
| calc_checks_consistency_of_intermediate_relations | not portable | `calc!` macro relation-consistency error | n/a |

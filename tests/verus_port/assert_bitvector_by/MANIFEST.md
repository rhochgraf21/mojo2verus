# assert_bitvector_by.rs

6 cases: 6 ported (0 verdicts match), 0 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test1 | ported | expect ok, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test2 | ported | expect ok, got translate failure; gap (missing feature): the `|` operator is not parsed at all (`unsupported: expression or_expr`) | no |
| test3 | ported | expect ok, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test1_fails | ported | expect fail 1, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test2_fails | ported | expect fail 1, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test3_fails | ported | expect fail 1, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |

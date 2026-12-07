# literals.rs (4 cases: 4 ported; 1/4 verdicts match)

| case | ported / not portable | reason or notes | verdict match |
|---|---|---|---|
| set_literal_0 | ported | `set![]` -> ghost `Set[int]()`, `=~=` -> `==` | NO: "Set keys must be integers or Bool (Verus hash-table key model)" — ghost/spec `Set[int]` values go through the exec Set model; no spec Set values (missing feature) |
| set_literal_1 | ported | `set![2int]` -> ghost `{2}` | NO: "unsupported: dict/set literal" (missing feature) |
| set_literal_2 | ported | `{2, 4}` vs `{4, 2}` | NO: "unsupported: dict/set literal" (missing feature) |
| seq_literals | ported | `seq![...]` -> ghost list literal, `s.index(2)` -> `s[2]` | yes |

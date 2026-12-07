# summer_school.rs

32 cases: 16 ported, 16 not portable; 14/16 ported verdicts match Verus.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| e01_pass | ported |  | yes (expect ok, got ok) |
| e01_fail | ported |  | yes (expect fail 1, got fail 1) |
| e02_pass | ported |  | yes (expect ok, got ok) |
| e02_fail | ported |  | yes (expect fail 1, got fail 1) |
| e03_pass | ported |  | yes (expect ok, got ok) |
| e03_fail | ported |  | yes (expect fail 2, got fail 2) |
| e04_pass | ported |  | yes (expect ok, got ok) |
| e04_fail | ported |  | yes (expect fail 1, got fail 1) |
| e05_pass | not portable | spec-level `Set<int>` literals (`set![..]`) and `=~=`; Mojo specs have no set literals | n/a |
| e05_fail | not portable | spec-level `Set<int>` literals (`set![..]`); Mojo specs have no set literals | n/a |
| e06_pass | not portable | spec-level set literals, `subset_of`, `difference`, `union`, `=~=` | n/a |
| e06_fail | not portable | spec-level set literals and `Set::len` | n/a |
| e07_pass | not portable | spec-level `Seq` literals (`seq![..]`), subrange slices `fibo[2..4]`, `Seq<Set<int>>` | n/a |
| e07_fail | not portable | spec-level `Seq`/`Set` literals and nested `Seq<Set<int>>` | n/a |
| e08_pass | not portable | #[ignore]d in Verus (type aliases of `Seq<Set<int>>`) | n/a |
| e08_fail | not portable | #[ignore]d in Verus (slices of sets) | n/a |
| e09_pass | ported | `int` fields as `Int`; proof-fn locals as `ghost(...)` | yes (expect ok, got ok) |
| e09_fail | ported | `int` fields as `Int`; proof-fn locals as `ghost(...)` | yes (expect fail 1, got fail 1) |
| e10_pass | not portable | multi-file crate (`mod directions;`) with a fieldless Rust enum and `match`; Mojo has no enums | n/a |
| e11_pass | not portable | Rust enums, `Set<HAlign>` quantification, `vstd::set_lib::lemma_len_subset` | n/a |
| e13_pass | not portable | multi-file crate, Rust enums with struct-like variants, `vstd::pervasive::arbitrary()` | n/a |
| e14_pass | not portable | `ISet::new`, `iset!`, `map!`, `Map::new`, `Seq::new`, `Set::range(..).filter`: spec collection constructors | n/a |
| e14_fail | not portable | `ISet::new`, `iset!`, `map!`, `Map::new`, `Seq::new`: spec collection constructors | n/a |
| e15_pass | not portable | `ISet` comprehension, `finite()`, `vstd::iset_lib::lemma_len_subset` | n/a |
| e15_fail | not portable | `ISet` comprehension and `finite()` | n/a |
| e16_pass | ported | Euclidean `/` as floor `//` (same on the cases used) | yes (expect ok, got ok) |
| e16_fail | ported |  | yes (expect fail 1, got fail 1) |
| e18_pass | not portable | needs `reveal_with_fuel(fibo, n)` (no DSL counterpart) and checks a Verus warning about `exec_allows_no_decreases_clause` | n/a |
| e19_pass | ported | `exec_allows_no_decreases_clause` as `@partial`; usize indices as `UInt` with `xs[Int(i)]` (the translator rejects UInt indices) | yes (expect ok, got ok) |
| e20_pass | ported | `forall\|i, j\|` as a two-binder `forall(Int, lambda i, j: ...)` | yes (expect ok, got ok) |
| e20_pass_with_ints | ported | gap (bug): `map(xs, lambda u: Int(u))` on `List[UInt64]` emits `map_values(\|u\| wrap_i64(u) as u64)` (element-type mismatch, rustc E0308); spec `map` cannot change the element type | no (expect ok, got verus failure) |
| e21_pass | ported | same `map(..., lambda u: Int(u))` bug as e20_pass_with_ints; `assert forall .. by { assert(..) }` bodies written as two helper lemmas | no (expect ok, got verus failure) |

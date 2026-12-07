# seqs.rs

7 cases: 1 ported (1 verdicts match), 6 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test1 | not portable | spec-only `Seq` API (`Seq::new` with a closure, `empty().push`, `s[a..b]`, `add`, `map`, `to_iset`, `seq![..]`) has no Mojo DSL counterpart | n/a |
| test1_fails1 | not portable | spec-only `Seq` API (`Seq::new` with a closure, `empty().push`, `s[a..b]`, `add`, `map`, `to_iset`, `seq![..]`) has no Mojo DSL counterpart | n/a |
| test1_fails2 | not portable | spec-only `Seq` API (`Seq::new` with a closure, `empty().push`, `s[a..b]`, `add`, `map`, `to_iset`, `seq![..]`) has no Mojo DSL counterpart | n/a |
| auto_extensionality_syntax1 | not portable | `assert_seqs_equal!` macro and spec `Seq::new`/`push` | n/a |
| auto_extensionality_syntax2 | not portable | `assert_seqs_equal!` macro and spec `Seq::new`/`push` | n/a |
| filter_lemmas | not portable | spec `seq![..]` literals, `+`, `push`, `filter_index`, `reveal_with_fuel`, `broadcast use` | n/a |
| range_syntax | ported | spec slices `s[a:b]`/`s[a:]`/`s[:b]`/`s[:]`, `..=b` -> `:b + 1`, mixed integer types as typed Mojo literals | yes |

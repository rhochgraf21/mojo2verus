# byte_string.rs

11 cases: 6 ported (0 verdicts match), 5 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| byte_string_opaque_without_reveal | not portable | fails in Verus only because byte-string literals are opaque until `reveal_byteslit`; Mojo literals are always transparent | n/a |
| byte_string_reveal_contents | ported | Mojo has no byte-string literals: `b".."` -> `"..".as_bytes()` (contents are valid UTF-8), `const` -> `comptime`, `reveal_byteslit` dropped, `bytes@ =~= seq![..]` -> `bytes == [..]`; gap (missing feature): comptime String constants rejected ("not a supported comptime integer expression"); also `as_bytes()` bound to a variable / compared whole is unsupported | no |
| byte_string_reveal_soundness | ported | gap (missing feature): "as_bytes() is only supported directly in len(...), indexing and `for` loops" (`var bytes = "RIFF".as_bytes()`) | no |
| byte_string_distinct_same_length | ported | `!(X === Y)` -> `X.as_bytes() != Y.as_bytes()`; gap: comptime String constants rejected | no |
| byte_string_same_literal_equal | ported | gap: comptime String constants rejected | no |
| reveal_byteslit_requires_literal | not portable | `reveal_byteslit` argument check (Verus-only) | n/a |
| reveal_byteslit_requires_one_argument | not portable | `reveal_byteslit` arity (Rust error) | n/a |
| reveal_byteslit_requires_proof_mode | not portable | `reveal_byteslit` mode check | n/a |
| byte_string_edge_cases | ported (5a acceptance) | partial: `empty`, `raw` (`br".."` -> `r"..".as_bytes()`), `escapes`; `non_utf8` omitted (`b"\x00\x80\xfe\xff"` is not UTF-8; Mojo string literals are UTF-8, `"\xff"` is U+00FF, two bytes); needs (5a) `as_bytes()` as a value compared with a list literal; currently translate failure "as_bytes() is only supported directly in len(...), indexing and `for` loops" | no |
| byte_string_in_struct | not portable | `b"\xff.."` byte strings (not UTF-8) in `&'static [u8]` struct fields | n/a |
| byte_string_equality_uses_view | ported | `uninterp spec fn` -> bodyless `@spec @trusted`; `external_body` fn -> `@trusted`; `&[u8]` result -> `List[UInt8]`; `b"hello world"` -> `List[UInt8]("hello world".as_bytes())` (exec) / `"hello world".as_bytes()` (spec); gap (missing feature): "`List` has no compile-time parameters" (`List[UInt8](span)` constructor) | no |

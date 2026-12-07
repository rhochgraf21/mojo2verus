# byte_char.rs

5 cases: 5 ported (1 verdicts match), 0 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| byte_char_literals | ported | Mojo has no byte-char literals: `b'c'` -> `UInt8(ord("c"))`, `const` -> `comptime`; `b'\xff'` -> `0xFF`; gap (missing feature): `ord(...)` not supported ("not a supported comptime integer expression" / "unknown function `ord`") | no |
| byte_char_set_literal_0 | ported | ghost `Set[UInt8]()`; `=~=` -> `==` | yes |
| byte_char_set_literal_1 | ported | ghost set literals of `UInt8(ord(" "))`; gap: "unknown function `ord`" | no |
| byte_char_set_literal_2 | ported | as above; gap: "unknown function `ord`" | no |
| byte_char_seq_literals | ported | ghost list literals of `UInt8(ord(..))`; gap: "unknown function `ord`" | no |

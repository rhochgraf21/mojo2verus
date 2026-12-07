# char.rs

5 cases: 4 ported (0 verdicts match), 1 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_char_is_whitespace | not portable | Rust `char::is_whitespace` (Unicode White_Space) has no Mojo counterpart: `Codepoint.is_python_space()`/`is_posix_space()` do not include U+3000 IDEOGRAPHIC SPACE, which the case asserts | n/a |
| test_char_is_whitespace_fails | ported | `is_whitespace` -> `is_python_space()` (same answer for 'a'); gap (missing feature): translate failure "method call on codepoint" (`is_python_space` not modeled) | no |
| test_char_len_utf8 | ported | `len_utf8()` -> `utf8_byte_length()`; gap (missing feature): "method call on codepoint" (`utf8_byte_length` not modeled) | no |
| test_char_len_utf8_fails | ported | same gap as test_char_len_utf8 | no |
| typ_invariant_issue2876 | ported | `&mut char` -> `mut c: Codepoint`; gap (bug): `Codepoint.ord("A").to_u32()` in a spec -> "method call on int" (spec `Codepoint.ord` is typed `int`, so `.to_u32()` is rejected) | no |

# strings.rs

53 cases: 40 ported (25 verdicts match), 13 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_pass_is_ascii | ported | expect ok, got ok | yes |
| test_fails_is_ascii | ported | expect fail 1, got fail 1 | yes |
| test_pass_get_char | ported | expect ok, got verus failure; gap (missing feature): `count_codepoints()` of a literal is not evaluated (recursive `count_cp` needs fuel) | no |
| test_fail_get_char | not portable | fails in Verus only because `reveal_strlit` is missing; Mojo string literals are always transparent | n/a |
| test_passes_len | ported | expect ok, got verus failure; gap (missing feature): `count_codepoints()` of a literal is not evaluated (recursive `count_cp` needs fuel) | no |
| test_fails_len | ported | expect fail 1, got fail 1 | yes |
| test_passes_substring | ported | expect ok, got ok | yes |
| test_fails_substring | ported | expect fail 1, got fail 1 | yes |
| test_str_index_ranges | not portable | `str::as_bytes_mut` via `assume_specification`, `unsafe`, `&mut str`, `Index`/`SliceIndex` trait calls, `Bound` pairs | n/a |
| test_str_index_ranges_fail | ported | expect fail 14, got fail 14; matches; note Mojo slices `s[byte=3:1]` are rejected by the translator's slice precondition as Rust panics | yes |
| test_passes_multi | ported | expect ok, got ok | yes |
| test_fails_multi | not portable | fails in Verus only because the `const` literals are not revealed; Mojo literals are always transparent | n/a |
| test_reveal_strlit_invalid_1 | not portable | `reveal_strlit` argument check (Verus-only) | n/a |
| test_reveal_strlit_invalid_2 | not portable | `reveal_strlit` arity (Rust error) | n/a |
| test_string_1_pass | ported | expect ok, got ok | yes |
| test_string_1_fail | ported | expect fail 1, got fail 1 | yes |
| test_strlit_neq | ported | expect ok, got translate failure; gap (missing feature): module-level `comptime x = "..."` string constants rejected (only integer comptime) | no |
| test_strlit_neq_soundness | ported | expect fail 1, got translate failure; gap (missing feature): comptime string constants rejected | no |
| test_char_passes | ported | expect ok, got translate failure; gap (missing feature): `Codepoint` is unknown to the translator | no |
| test_char_fails | ported | expect fail 1, got translate failure; gap (missing feature): `Codepoint` is unknown to the translator | no |
| test_char_unicode_passes | ported | expect ok, got translate failure; gap (missing feature): `Codepoint` is unknown to the translator | no |
| test_len_return_passes | ported | expect ok, got verus failure; gap (missing feature): `count_codepoints()` of a literal is not evaluated (recursive `count_cp` needs fuel) | no |
| test_get_unicode_passes | ported | expect ok, got ok | yes |
| test_unicode_substring_passes | ported | expect ok, got verus failure; gap (missing feature): `count_codepoints()` of a literal is not evaluated (recursive `count_cp` needs fuel) | no |
| test_unicode_mixed_chars | ported | expect ok, got ok | yes |
| test_string_2_pass | ported | expect ok, got ok | yes |
| test_string_2_fail | ported | expect fail 1, got fail 1 | yes |
| test_string_is_ascii_roundtrip | ported | expect ok, got ok | yes |
| test_ascii_handling_passes | ported | expect ok, got ok | yes |
| test_ascii_ascii_handling_fails | not portable | `get_ascii` requires `is_ascii`; Mojo's byte access has no ASCII precondition | n/a |
| test_char_conversion_passes | ported | expect ok, got translate failure; gap (missing feature): `Codepoint` is unknown to the translator | no |
| test_char_conversion_fails | ported | expect fail 1, got translate failure; gap (missing feature): `Codepoint` is unknown to the translator | no |
| test_char_conversion_u32 | ported | expect ok, got translate failure; gap (missing feature): `Codepoint` is unknown to the translator | no |
| test_strslice_get | ported | expect ok, got ok; `get_char(0) as u8` on an ASCII string is `as_bytes()[0]` | yes |
| test_strslice_as_bytes_passes | ported | expect ok, got translate failure; gap (missing feature): `List[UInt8](s.as_bytes())` rejected (`List` has no compile-time parameters) | no |
| test_strslice_as_bytes_fails | not portable | fails because vstd's `as_bytes` needs `is_ascii` for its length spec; Mojo `as_bytes()` has no such precondition | n/a |
| test_append_1 | ported | expect ok, got ok | yes |
| test_append_2 | ported | expect ok, got ok | yes |
| test_concat_1 | ported | expect ok, got ok | yes |
| test_concat_2 | ported | expect ok, got ok | yes |
| char_clipping_and_ranges | not portable | Rust `char` range axioms and spec casts `x as char` from any integer; Mojo `Codepoint` has no spec counterpart of these casts | n/a |
| test_reveal_empty_string_issue1240 | ported | expect fail 1, got fail 1 | yes |
| test_chars_iterator | ported (5a acceptance) | `s.chars()` -> `var chars_it = s.codepoints()`, `for c in chars_it`; `it.index()` -> `loop_index()`; `it.seq()[..it.index()].filter(is_a).len()` -> `s[codepoint=0:loop_index()].count("a")`; ghost hint asserts dropped; needs (5a) `codepoints()` iteration, `s[codepoint=a:b]`, `count`; currently translate failure "String.codepoints is not modeled" | no |
| test_string_deref | ported | expect ok, got ok | yes |
| test_string_push_pop | not portable | Mojo 1.2 `String` has no `pop()` returning a char | n/a |
| test_string_push_pop_fails | not portable | Mojo 1.2 `String` has no `pop()` | n/a |
| test_string_push_str | ported | expect ok, got ok | yes |
| test_string_push_str_fails | ported | expect fail 1, got fail 1 | yes |
| test_string_is_empty_and_clear | not portable | Mojo 1.2 `String` has no `clear()` (compile error 'no attribute clear') | n/a |
| test_string_is_empty_and_clear_fails | not portable | Mojo 1.2 `String` has no `clear()` | n/a |
| str_equality_uses_view | not portable | `uninterp spec fn` and `external_body` functions over an opaque source type | n/a |
| test_strlit_view_id_literal_disequality | ported (5a acceptance) | now a full port: `map_keys` added as an exec `Dict[String, Int]` from the dict literal `{"hello": 1, "world": 2}`, `remove` -> `pop` (needs 5a String keys, Dict literals, `pop`; currently translate failure "unsupported: dict literal / empty braces"); earlier gaps remain: spec `s != t` on literals is emitted as `!(seq![..] =~= seq![..])`, which Verus does not prove when the lengths differ (`prefix`, `empty_string`); `count_codepoints()` of a literal is not evaluated (`with_reveal`) | no |
| test_strlit_view_id_no_spurious_disequality | ported | expect fail 1, got fail 1 | yes |

# utf8.rs

1 cases: 0 ported (0 verdicts match), 1 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_encode_utf8_concat_length_is_a_free_corollary | not portable | spec-only `Seq<char>` and vstd `encode_utf8`/`group_utf8_lib`; Mojo specs have no codepoint sequences (String is a byte model) | n/a |

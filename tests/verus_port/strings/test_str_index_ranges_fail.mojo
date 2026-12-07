# verus-test: strings.rs::test_str_index_ranges_fail
# verus-expect: fail 14
# `&str` slicing is Mojo `s[byte=a:b]`; inclusive ranges `a..=b` are `a:b+1` and `(Excluded(a), Included(b))` is `a+1:b+1`.
# `valid_utf8` always holds for a Mojo String; `s.len()` is `byte_length()`; `is_char_boundary` is a spec
# function over the bytes (not a UTF-8 continuation byte 0b10xxxxxx).
@spec
def is_char_boundary(s: String, i: Int) -> Bool:
    return i == 0 or i == s.byte_length() or (0 < i and i < s.byte_length() and (s.as_bytes()[i] < 128 or s.as_bytes()[i] >= 192))


@requires(s.byte_length() == 5)
def bound_pair_end_out_of_bounds(s: String):
    _ = s[byte=0:6]  # FAILS


@requires(s.byte_length() == 5)
@requires(not is_char_boundary(s, 2))
@requires(is_char_boundary(s, 4))
def bound_pair_start_not_char_boundary(s: String):
    _ = s[byte=2:4]  # FAILS


@requires(s.byte_length() == 5)
@requires(is_char_boundary(s, 1))
@requires(is_char_boundary(s, 3))
def range_start_after_end(s: String):
    _ = s[byte=3:1]  # FAILS


@requires(s.byte_length() == 5)
def range_end_out_of_bounds(s: String):
    _ = s[byte=3:7]  # FAILS


@requires(s.byte_length() == 5)
@requires(not is_char_boundary(s, 1))
@requires(is_char_boundary(s, 3))
def range_start_not_char_boundary(s: String):
    _ = s[byte=1:3]  # FAILS


@requires(s.byte_length() == 5)
@requires(is_char_boundary(s, 1))
@requires(not is_char_boundary(s, 3))
def range_end_not_char_boundary(s: String):
    _ = s[byte=1:3]  # FAILS


@requires(s.byte_length() == 5)
def range_from_out_of_bounds(s: String):
    _ = s[byte=7:]  # FAILS


@requires(s.byte_length() == 5)
@requires(not is_char_boundary(s, 2))
def range_from_not_char_boundary(s: String):
    _ = s[byte=2:]  # FAILS


@requires(s.byte_length() == 5)
def range_inclusive_end_out_of_bounds(s: String):
    _ = s[byte=1:6]  # FAILS


@requires(s.byte_length() == 5)
@requires(is_char_boundary(s, 1))
@requires(not is_char_boundary(s, 4))
def range_inclusive_end_not_char_boundary(s: String):
    _ = s[byte=1:4]  # FAILS


@requires(s.byte_length() == 5)
def range_to_out_of_bounds(s: String):
    _ = s[byte=:7]  # FAILS


@requires(s.byte_length() == 5)
@requires(not is_char_boundary(s, 4))
def range_to_not_char_boundary(s: String):
    _ = s[byte=:4]  # FAILS


@requires(s.byte_length() == 5)
def range_to_inclusive_out_of_bounds(s: String):
    _ = s[byte=:6]  # FAILS


@requires(s.byte_length() == 5)
@requires(not is_char_boundary(s, 4))
def range_to_inclusive_not_char_boundary(s: String):
    _ = s[byte=:4]  # FAILS

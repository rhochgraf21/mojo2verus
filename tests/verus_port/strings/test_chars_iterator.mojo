# verus-test: strings.rs::test_chars_iterator
# verus-expect: ok
# `s.chars()` is Mojo's `s.codepoints()`; `for c in it: chars_it` is `for c in chars_it` and
# `it.index()` is `loop_index()` (codepoints consumed so far). `it.seq()[..it.index()]` is the codepoint
# prefix `s[codepoint=0:loop_index()]`, and `.filter(|c| c == 'a').len()` of it is `.count("a")` (a
# one-codepoint needle: occurrences cannot overlap). `'a'` is `Codepoint.ord("a")`; `usize` is `UInt`.
# `reveal_strlit` / `reveal(Seq::filter)` have no counterpart (Mojo literals and String methods are
# transparent); the ghost `prev_chars`/`next_chars` hint asserts are dropped (they name iterator ghost
# state that Mojo specs cannot name).
def test():
    var s = String("abca")
    var num_as: UInt = 0
    var chars_it = s.codepoints()
    for c in chars_it:
        invariant(num_as == s[codepoint=0:loop_index()].count("a"))
        if c == Codepoint.ord("a"):
            num_as += 1

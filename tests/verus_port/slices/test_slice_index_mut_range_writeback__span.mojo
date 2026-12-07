# verus-test: slices.rs::test_slice_index_mut_range_writeback
# verus-expect: ok
# Span variant: `&mut [u8]` is a `Span[mut=True, UInt8, _]` argument; `&mut s[a..b]` is `var sub = s[a:b]`
# (a mutable sub-Span aliasing `s`; inclusive ends are `b + 1`); `sub@` is `sub`; `old(s)@[a..b]` is `old(s)[a:b]`.
# `final(s)@ == old(s)@.update(i, x).update(j, y)` (no Seq `update` in the DSL) is stated pointwise:
# same length, the two updated positions, every other position unchanged.
@requires(len(s) == 5)
@ensures(len(s) == 5 and s[1] == 99 and s[2] == 88)
@ensures(forall(Int, lambda i: implies(0 <= i and i < 5 and i != 1 and i != 2, s[i] == old(s)[i])))
def range_writeback(s: Span[mut=True, UInt8, _]):
    var sub = s[1:3]
    sub[0] = 99
    sub[1] = 88


@requires(len(s) == 5)
@ensures(len(s) == 5 and s[0] == 99 and s[1] == 88)
@ensures(forall(Int, lambda i: implies(0 <= i and i < 5 and i != 0 and i != 1, s[i] == old(s)[i])))
def range_to_writeback(s: Span[mut=True, UInt8, _]):
    var sub = s[:2]
    sub[0] = 99
    sub[1] = 88


@requires(len(s) == 5)
@ensures(len(s) == 5 and s[3] == 99 and s[4] == 88)
@ensures(forall(Int, lambda i: implies(0 <= i and i < 5 and i != 3 and i != 4, s[i] == old(s)[i])))
def range_from_writeback(s: Span[mut=True, UInt8, _]):
    var sub = s[3:]
    sub[0] = 99
    sub[1] = 88


@requires(len(s) == 5)
@ensures(len(s) == 5 and s[0] == 99 and s[1] == 88)
@ensures(forall(Int, lambda i: implies(0 <= i and i < 5 and i != 0 and i != 1, s[i] == old(s)[i])))
def range_to_inclusive_writeback(s: Span[mut=True, UInt8, _]):
    var sub = s[: 1 + 1]
    sub[0] = 99
    sub[1] = 88


@requires(len(s) == 5)
@ensures(len(s) == 5 and s[0] == 99 and s[4] == 88)
@ensures(forall(Int, lambda i: implies(0 <= i and i < 5 and i != 0 and i != 4, s[i] == old(s)[i])))
def range_full_writeback(s: Span[mut=True, UInt8, _]):
    var sub = s[:]
    sub[0] = 99
    sub[4] = 88


@requires(len(s) == 5)
@ensures(len(s) == 5 and s[1] == 99 and s[3] == 88)
@ensures(forall(Int, lambda i: implies(0 <= i and i < 5 and i != 1 and i != 3, s[i] == old(s)[i])))
def range_inclusive_writeback(s: Span[mut=True, UInt8, _]):
    var sub = s[1 : 3 + 1]
    sub[0] = 99
    sub[2] = 88

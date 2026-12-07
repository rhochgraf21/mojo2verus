# verus-test: slices.rs::test_slice_index_mut_ranges
# verus-expect: ok
# Span variant: `&mut [u8]` is a `Span[mut=True, UInt8, _]` argument; `&mut s[a..b]` is `var sub = s[a:b]`
# (a mutable sub-Span aliasing `s`; inclusive ends are `b + 1`); `sub@` is `sub`; `old(s)@[a..b]` is `old(s)[a:b]`.
def range_index_mut(s: Span[mut=True, UInt8, _]):
    assume(len(s) == 5)
    var sub = s[1:3]
    prove(sub == old(s)[1:3])
    sub[0] = 99
    sub[1] = 88
    prove(sub == [UInt8(99), UInt8(88)])


def range_to_index_mut(s: Span[mut=True, UInt8, _]):
    assume(len(s) == 5)
    var sub = s[:3]
    prove(sub == old(s)[0:3])
    sub[0] = 99
    prove(sub[0] == 99)


def range_from_index_mut(s: Span[mut=True, UInt8, _]):
    assume(len(s) == 5)
    var sub = s[2:]
    prove(sub == old(s)[2:5])
    sub[0] = 99
    prove(sub[0] == 99)


def range_to_inclusive_index_mut(s: Span[mut=True, UInt8, _]):
    assume(len(s) == 5)
    var sub = s[: 3 + 1]
    prove(sub == old(s)[0:4])
    sub[3] = 99
    prove(sub[3] == 99)


def range_full_index_mut(s: Span[mut=True, UInt8, _]):
    assume(len(s) == 5)
    var sub = s[:]
    prove(sub == old(s))
    sub[4] = 99
    prove(sub[4] == 99)


def range_inclusive_index_mut(s: Span[mut=True, UInt8, _]):
    assume(len(s) == 5)
    var sub = s[1 : 3 + 1]
    prove(sub == old(s)[1:4])
    sub[0] = 99
    prove(sub[0] == 99)

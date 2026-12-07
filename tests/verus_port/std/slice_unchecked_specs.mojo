# verus-test: std.rs::slice_unchecked_specs
# verus-expect: ok
# `&[u8]` is `Span[UInt8, _]`, `&mut [u8]` is `Span[mut=True, UInt8, _]`. `unsafe { s.get_unchecked(i) }`
# is `s.unsafe_get(i)` (no bounds check; a reference), `s.get_unchecked(a..b)` is
# `s.unsafe_subspan(offset=a, length=b - a)`, `get_unchecked_mut(i)` is `ref x = s.unsafe_get(i)`,
# `split_at_unchecked(mid)` / `split_at_mut_unchecked(mid)` are the two `unsafe_subspan`s.
# `s@.subrange(a, b)` is `s[a:b]`; `s@ == old(s)@.update(i, 7)` (no Seq `update` in the DSL) is stated
# pointwise; the `let ghost lv = l@` snapshots in `split_mut` are inlined (nothing writes in between).
@requires(i < len(s))
def get_usize(s: Span[UInt8, _], i: UInt):
    var x = s.unsafe_get(i)
    prove(x == s[i])


@requires(a <= b and b <= len(s))
def get_range(s: Span[UInt8, _], a: UInt, b: UInt):
    var sub = s.unsafe_subspan(offset=Int(a), length=Int(b) - Int(a))
    prove(sub == s[a:b])


@requires(i < len(s))
def get_mut(s: Span[mut=True, UInt8, _], i: UInt):
    ref x = s.unsafe_get(i)
    prove(x == old(s)[i])
    x = 7
    prove(len(s) == len(old(s)) and s[i] == 7)
    prove(forall(Int, lambda j: implies(0 <= j and j < len(s) and j != i, s[j] == old(s)[j])))


@requires(mid <= len(s))
def split(s: Span[UInt8, _], mid: UInt):
    var l = s.unsafe_subspan(offset=0, length=Int(mid))
    var r = s.unsafe_subspan(offset=Int(mid), length=len(s) - Int(mid))
    prove(l == s[0:mid])
    prove(r == s[mid:len(s)])


@requires(mid <= len(s))
def split_mut(s: Span[mut=True, UInt8, _], mid: UInt):
    var l = s.unsafe_subspan(offset=0, length=Int(mid))
    var r = s.unsafe_subspan(offset=Int(mid), length=len(s) - Int(mid))
    prove(l == old(s)[0:mid])
    prove(r == old(s)[mid:len(old(s))])
    prove(s == l + r)

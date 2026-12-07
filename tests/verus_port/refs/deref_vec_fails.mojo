# verus-test: refs.rs::deref_vec_fails
# verus-expect: fail 2
# `v.as_slice()` is `Span(v)`, `v.deref()` is `v[:]`, the deref coercion `let s2: &[u8] = &v` is the
# implicit `List` -> `Span` conversion; `v.iter()` is `iter(v)`. `test1` takes its `Vec` by value in Rust;
# it is read-only here (see deref_vec_ok).
def test1(v: List[UInt8]):
    var s0 = Span(v)
    var s1 = v[:]
    var s2: Span[UInt8, origin_of(v)] = v
    var i2 = iter(v)
    prove(s0 == s1)
    prove(not (s0 == s2))  # FAILS


def test2(v: List[UInt8]):
    var s0 = Span(v)
    var s1 = v[:]
    var s2: Span[UInt8, origin_of(v)] = v
    var i2 = iter(v)
    prove(s0 == s1)
    prove(not (s0 == s2))  # FAILS

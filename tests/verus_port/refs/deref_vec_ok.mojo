# verus-test: refs.rs::deref_vec_ok
# verus-expect: ok
# `v.as_slice()` is `Span(v)`, `v.deref()` is the full slice `v[:]`, the deref coercion `let s2: &[u8] = &v`
# is Mojo's implicit `List` -> `Span` conversion in a typed declaration; `s@` is the span itself;
# `v.iter()` is `iter(v)`. `test1` takes `v: Vec<u8>` by value in Rust; it is a read-only argument here
# because every span of an owned (`var`) Mojo argument is a mutable borrow that invalidates the others,
# unlike Rust's shared `&[u8]`.
def test1(v: List[UInt8]):
    var s0 = Span(v)
    var s1 = v[:]
    var s2: Span[UInt8, origin_of(v)] = v
    prove(s0 == s1)
    prove(s0 == s2)
    var i2 = iter(v)


def test2(v: List[UInt8]):
    var s0 = Span(v)
    var s1 = v[:]
    var s2: Span[UInt8, origin_of(v)] = v
    prove(s0 == s1)
    prove(s0 == s2)
    var i2 = iter(v)

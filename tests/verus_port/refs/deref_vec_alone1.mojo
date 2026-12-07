# verus-test: refs.rs::deref_vec_alone1
# verus-expect: ok
# The deref coercion `let s2: &[u8] = &v` is Mojo's implicit `List` -> `Span` conversion in a typed
# declaration. `test1` takes its `Vec` by value in Rust (an owned `var v` here).
def test1(var v: List[UInt8]):
    var s2: Span[UInt8, origin_of(v)] = v


def test2(v: List[UInt8]):
    var s2: Span[UInt8, origin_of(v)] = v

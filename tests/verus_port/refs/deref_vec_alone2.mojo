# verus-test: refs.rs::deref_vec_alone2
# verus-expect: ok
# `v.iter()` (the slice iterator through `Vec`'s deref) is `iter(v)`. `test1` takes its `Vec` by value in
# Rust (an owned `var v` here).
def test1(var v: List[UInt8]):
    var i2 = iter(v)


def test2(v: List[UInt8]):
    var i2 = iter(v)

# verus-test: refs.rs::test_return_ref_0
# verus-expect: ok
# `p: &u64` -> `ref p: UInt64` (a by-reference argument; a plain UInt64 argument is register-passed and
# has no memory origin); returning `&u64` is a `ref [p]` return.
@ensures(result == p)
def return_ref(ref p: UInt64) -> ref [p] UInt64:
    return p


def test_ret():
    var a: UInt64 = 2
    ref b = return_ref(a)
    prove(b == 2)

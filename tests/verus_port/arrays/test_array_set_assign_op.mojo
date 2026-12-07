# verus-test: arrays.rs::test_array_set_assign_op
# verus-expect: ok
# `ar: &mut [usize; 20]` is `mut ar: Array[UInt, 20]`; `old(ar)` in requires is the argument itself.
# `ar[ar[0]] += 1` is a Mojo aliasing error (ar borrowed mutably and immutably); Rust evaluates the index
# first, which `var k = ar[0]` makes explicit.
@requires(ar[0] == 1)
@requires(ar[2] == 2)
@ensures(ar[0] == 2)
@ensures(ar[2] == 3)
def test(mut ar: Array[UInt, 20]):
    ar[0] += 1
    var k = ar[0]
    ar[k] += 1

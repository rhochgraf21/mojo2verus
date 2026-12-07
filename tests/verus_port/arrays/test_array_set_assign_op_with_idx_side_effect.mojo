# verus-test: arrays.rs::test_array_set_assign_op_with_idx_side_effect
# verus-expect: ok
@requires(i < 10)
@ensures(result == old(i))
@ensures(i == old(i) + 1)
def potential_side_effect(mut i: UInt) -> UInt:
    var oldi = i
    i = i + 1
    return oldi


@requires(ar[0] < 10)
@ensures(ar[0] == old(ar)[0] + 1)
@ensures(ar[1] == 1)
def test(mut ar: Array[UInt, 20]):
    var i: UInt = 0
    ar[potential_side_effect(i)] += 1
    ar[potential_side_effect(i)] = 1
    prove(i == 2)

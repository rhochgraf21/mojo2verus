# verus-test: arrays.rs::test_array_set_wrong_type
# verus-expect: reject
@ensures(ar[0] == 1)
def test(mut ar: Array[UInt8, 20]):
    ar[0] = UInt64(1)

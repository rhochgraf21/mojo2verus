# verus-test: arrays.rs::test_array_set
# verus-expect: fail 1
@ensures(ar[0] == 1)
def test(mut ar: Array[UInt8, 20]):
    ar[0] = 1


def test2():
    var ar2 = Array[UInt8, 20](fill=0)
    ar2[21] = 1  # FAILS

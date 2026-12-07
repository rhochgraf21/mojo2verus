# verus-test: arrays.rs::test_array_equality_uses_view
# verus-expect: ok
# Spec `==` on arrays compares their Seq views.
@ensures(result == (left == right))
def check[N: Int](left: Array[UInt8, N], right: Array[UInt8, N]) -> Bool:
    return left == right

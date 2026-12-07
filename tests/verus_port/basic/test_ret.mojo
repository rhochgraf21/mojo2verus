# verus-test: basic.rs::test_ret
# verus-expect: fail 1
# proof_note attribute dropped.
@proof
@requires(a <= b)
@ensures(result <= a + b)
@ensures(result <= a + a)  # FAILS
@ensures(result <= b + b)
def test_ret(a: int, b: int) -> int:
    return a + b

# verus-test: loops.rs::while_b_fail
# verus-expect: fail 1
@partial
def test(b: Bool):
    while b:
        loop_ensures(not b)  # FAILS (Verus: at the break)
        break
    prove(not b)

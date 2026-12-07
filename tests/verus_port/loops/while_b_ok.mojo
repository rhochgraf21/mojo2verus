# verus-test: loops.rs::while_b_ok
# verus-expect: ok
@partial
def test(b: Bool):
    while b:
        loop_ensures(not b)
        pass
    prove(not b)

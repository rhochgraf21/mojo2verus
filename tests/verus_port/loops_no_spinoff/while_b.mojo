# verus-test: loops_no_spinoff.rs::while_b
# verus-expect: ok
@partial
def test(b: Bool):
    while b:
        pass
    prove(not b)

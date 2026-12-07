# verus-test: loops.rs::while_b2
# verus-expect: ok
@partial
def test(b: Bool):
    while b:
        while b:
            break
    prove(not b)

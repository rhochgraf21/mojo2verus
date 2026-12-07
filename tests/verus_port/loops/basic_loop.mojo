# verus-test: loops.rs::basic_loop
# verus-expect: ok
@partial
def test():
    var a = ghost(5)
    while True:
        invariant(a > 0)
        a = ghost(a + 1)

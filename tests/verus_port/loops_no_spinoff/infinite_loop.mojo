# verus-test: loops_no_spinoff.rs::infinite_loop
# verus-expect: ok
@partial
def test():
    while True:
        pass
    prove(False)

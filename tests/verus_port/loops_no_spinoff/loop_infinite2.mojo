# verus-test: loops_no_spinoff.rs::loop_infinite2
# verus-expect: ok
@partial
def test():
    while True:
        while True:
            break
    prove(False)

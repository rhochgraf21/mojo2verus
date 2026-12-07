# verus-test: loops_no_spinoff.rs::loop_break_false
# verus-expect: fail 1
@partial
def test():
    while True:
        break
    prove(False)  # FAILS

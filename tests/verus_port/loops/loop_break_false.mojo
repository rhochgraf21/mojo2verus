# verus-test: loops.rs::loop_break_false
# verus-expect: fail 1
@partial
def test():
    while True:
        break
    prove(False)  # FAILS

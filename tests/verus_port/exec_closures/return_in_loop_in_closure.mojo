# verus-test: exec_closures.rs::return_in_loop_in_closure
# verus-expect: ok
def test_loop():
    def r():
        while True:
            decreases(0)
            return

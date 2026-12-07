# verus-test: loops_no_spinoff.rs::spinoff_attribute_fail
# verus-expect: fail 1
# Verus: #[verifier::loop_isolation(true)] on the function makes the loop body forget `x == 10`.
# mojo2verus always emits loop_isolation(false), so the assertion verifies: legitimate difference.
@partial
def test_loop():
    var x = 10
    while True:
        prove(x == 10)  # FAILS

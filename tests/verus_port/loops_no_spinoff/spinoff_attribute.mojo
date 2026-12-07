# verus-test: loops_no_spinoff.rs::spinoff_attribute
# verus-expect: ok
# module-level #![verifier::loop_isolation(false)]: mojo2verus always uses loop_isolation(false).
@partial
def test_loop():
    var x = 10
    while True:
        prove(x == 10)

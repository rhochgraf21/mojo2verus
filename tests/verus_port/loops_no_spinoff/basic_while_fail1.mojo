# verus-test: loops_no_spinoff.rs::basic_while_fail1
# verus-expect: fail 1
@partial
def test1():
    var i = 0
    while i < 10:
        i = i + 1
    prove(i == 10)  # FAILS

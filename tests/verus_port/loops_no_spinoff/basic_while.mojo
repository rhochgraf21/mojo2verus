# verus-test: loops_no_spinoff.rs::basic_while
# verus-expect: ok
@partial
def test1():
    var i = 0
    while i < 10:
        invariant(i <= 10)
        i = i + 1
    prove(i == 10)

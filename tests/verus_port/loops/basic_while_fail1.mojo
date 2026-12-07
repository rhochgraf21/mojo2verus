# verus-test: loops.rs::basic_while_fail1
# verus-expect: fail 1
def test1():
    var i = 0
    while i < 10:
        decreases(10 - i)
        i = i + 1
    prove(i == 10)  # FAILS

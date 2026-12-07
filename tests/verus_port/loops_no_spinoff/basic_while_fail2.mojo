# verus-test: loops_no_spinoff.rs::basic_while_fail2
# verus-expect: fail 1
@partial
def test1():
    var i = 0
    var j = 0
    while i < 10:
        i = i + 1
        while j < 5:
            j = j + 1
    prove(j == 0)  # FAILS

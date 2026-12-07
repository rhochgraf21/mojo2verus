# verus-test: loops.rs::basic_while_fail2
# verus-expect: fail 1
def test1():
    var i = 0
    var j = 0
    while i < 10:
        decreases(10 - i)
        i = i + 1
        while j < 5:
            decreases(5 - j)
            j = j + 1
    prove(j == 0)  # FAILS

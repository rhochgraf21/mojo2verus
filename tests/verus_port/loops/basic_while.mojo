# verus-test: loops.rs::basic_while
# verus-expect: ok
def test1():
    var i = 0
    while i < 10:
        invariant(i <= 10)
        decreases(10 - i)
        i = i + 1
    prove(i == 10)

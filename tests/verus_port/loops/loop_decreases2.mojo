# verus-test: loops.rs::loop_decreases2
# verus-expect: fail 2
@partial
def test1():
    var i: UInt8 = 100
    var j: UInt8 = 100
    while i > 0:
        decreases(i)
        while j > 0:
            decreases(j)
            j = j - 1
        i = i - 1


@partial
def test2():
    var i: UInt8 = 100
    var j: UInt8 = 100
    while i > 0:
        decreases(i)
        while j > 0:  # FAILS
            decreases(j)
            pass
        i = i - 1


@partial
def test3():
    var i: UInt8 = 100
    var j: UInt8 = 100
    while i > 0:  # FAILS
        decreases(i)
        while j > 0:
            decreases(j)
            j = j - 1

# verus-test: loops.rs::loop_decreases1
# verus-expect: fail 2
@partial
def test1():
    var i: UInt8 = 100
    while True:
        decreases(i)
        if i == 0:
            break
        if i == 20:
            continue  # FAILS
        i = i - 1


@partial
def test2():
    var i: UInt8 = 100
    while True:  # FAILS
        decreases(i)
        if i == 0:
            break
        if i == 20:
            i = i - 1
            continue

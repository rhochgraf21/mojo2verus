# verus-test: examples/statements.rs
# verus-expect: ok
def main():
    pass


def test_if(b: Bool):
    var x: UInt32 = 0
    if b:
        x = 10
    prove(implies(b, x == 10))
    if b:
        x = x + 3
        x = x + 4
    else:
        x = x + 2
    prove(implies(b, x == 17))
    prove(implies(not b, x == 2))
    prove(x == (17 if b else 2))
    if x == 0:
        prove(False)
    elif x == 1:
        prove(False)
    elif x == 2:
        prove(not b)
    else:
        prove(x == 17)


def test_loop():
    var i: UInt64 = 10
    var b1: UInt8 = 20
    var b2: UInt8 = 200
    var b3: UInt8 = 30
    while i < 100:
        invariant(10 <= i)
        invariant(i <= 100)
        invariant(b1 == i * 2)
        decreases(100 - i)
        prove(b2 <= 255)
        i = i + 1
        b1 = b1 + 2
        b2 = b2 // 2
    prove(b1 == 200)
    prove(b3 == 30)

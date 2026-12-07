# verus-test: examples/guide/equality.rs
# verus-expect: ok
# equal3's spec block `{ let eq1 = x == y; let eq2 = y == x; eq1 ==> eq2 }` is inlined.
def equal1(x: UInt8, y: UInt8):
    var eq1 = x == y
    var eq2 = y == x
    prove(implies(eq1, eq2))


def equal3(x: UInt8, y: UInt8):
    prove(implies(x == y, y == x))


def main():
    pass

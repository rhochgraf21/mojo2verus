# Observed on Mojo 1.2.0 (found by tests/qa/fuzz.py): `MIN // -1` and `MIN % -1` have no reliable result.
# Output of this file: `div -32768 rem 0` and `loop 13768`. The loop computes x ^ y ^ MIN with x and y two
# results of MIN // -1, so equal results would print -32768: the two results differ, or are garbage. In other
# programs `MIN % -1` printed -32768 (not 0), fuzz seed 92 printed an address-like value for Int, and fuzz seed 81
# trapped. The translator makes `!(a == MIN && b == -1)` an obligation for `//` and `%` in every mode.
def div(a: Int16, b: Int16) -> Int16:
    return a // b


def rem(a: Int16, b: Int16) -> Int16:
    return a % b


def main():
    # runtime operands through a function
    print("div", div(Int16(-32768), Int16(-1)), "rem", rem(Int16(-32768), Int16(-1)))
    # the shape of fuzz seed 81: a divisor computed in a loop
    var acc = Int16(0)
    for i in range(3):
        var d = (Int16(i) - Int16(2)) | Int16(1)  # -1 at i == 0 and 1
        acc = acc ^ (Int16(-32768) // d)
    print("loop", acc)

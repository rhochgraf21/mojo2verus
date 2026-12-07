# verus-test: examples/guide/requires_ensures.rs
# verus-expect: ok
@trusted
@requires(-99 <= i and i < 100)
def print_two_digit_number(i: Int8):
    print("The answer is", i)


@requires(-16 <= x1 and x1 < 16)
@ensures(result == 8 * x1)
def octuple(x1: Int8) -> Int8:
    var x2 = x1 + x1
    var x4 = x2 + x2
    return x4 + x4


def main():
    var n = octuple(10)
    prove(n == 80)
    print_two_digit_number(n)

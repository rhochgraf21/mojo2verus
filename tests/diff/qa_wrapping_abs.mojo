# check-flags: --wrapping
# Found by tests/qa/fuzz.py: abs(MIN) wraps in Mojo (abs(Int8(-128)) == -128); under wrapping semantics the
# translation negated without wrapping. abs of an unsigned value is the value.
@ensures(implies(x != Int8.MIN, result >= 0))
def f(x: Int8) -> Int8:
    return abs(x)


def main():
    print(f(Int8(-128)), f(Int8(-5)), abs(Int.MIN), abs(Int128.MIN), abs(Int16(-32768)), abs(UInt8(200)))

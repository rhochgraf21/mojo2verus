# expect-stage: verus
# A value parameter `value: Scalar[dtype]` given `Int32(100000)` keeps its type: `value * value` is Int32
# arithmetic, which overflows here, so verification fails (computed in Int it would not overflow).


def square[dtype: DType, //, value: Scalar[dtype]]() -> Scalar[dtype]:
    return value * value


def main():
    print(square[Int32(100000)]())

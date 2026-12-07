# DType values: equality, printing, kind predicates (from the observed DType table), a proof over a predicate.
def describe(d: DType) -> Bool:
    return d.is_signed() and d.is_integral()


def main():
    var a = DType.int32
    var b = DType.uint8
    print(a, b, a == b, a != b, describe(a), describe(b), b.is_unsigned(), DType.float16.is_half_float())
    prove(describe(DType.int64))

# verus-test: regression.rs::const_in_array_types_regression_1334
# verus-expect: ok
comptime TEST = 4


def get_array() -> Array[UInt8, TEST]:
    return Array[UInt8, TEST](fill=0)

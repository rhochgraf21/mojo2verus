# expect-error: power of two
# expect-stage: translate
def f():
    var a = SIMD[DType.int32, 3](1, 2, 3)
    print(a)

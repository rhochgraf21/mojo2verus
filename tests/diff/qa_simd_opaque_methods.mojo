# check-flags: --wrapping
# Opaque fallback for SIMD/Bool methods without a model: they translate (never run here), the rest runs.
def main():
    var x = SIMD[DType.int32, 4](1, 2, 3, 4)
    var c = Int32(5)
    print("start")
    if len(x) > 100:
        _ = x.clamp(x, x)
        _ = c.fma(c, c)
        _ = x.reduce_bit_count()
        var b = True
        _ = b.__lt__(False)

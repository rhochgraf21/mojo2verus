# DType parameters and parameter inference from argument types: a bare `T`, `Scalar[dt]`, `SIMD[dt, n]` and List/Dict
# element types; the `//` marker (parameters before it are inferred; explicit `f[...]` arguments bind the ones after
# it). Generic functions are verified per instantiation.
@requires(x > -50 and x < 50)
@ensures(result == x + x)
def twice[dtype: DType](x: Scalar[dtype]) -> Scalar[dtype]:
    return x + x


@wrapping
def sum_lanes[dtype: DType, //, n: Int](v: SIMD[dtype, n]) -> Scalar[dtype]:
    return v.reduce_add()


@requires(len(xs) > 0)
def first[T: Copyable](xs: List[T]) -> T:
    return xs[0].copy()


def pick[K: Copyable & Hashable & Equatable, V: Copyable](d: Dict[K, V], k: K, dflt: V) raises -> V:
    if k in d:
        return d[k].copy()
    return dflt.copy()


def main() raises:
    print(twice(Int8(3)), twice(UInt16(7)), twice[DType.int32](Int32(-4)))
    print(sum_lanes[4](SIMD[DType.int16, 4](1, 2, 3, 4)), sum_lanes[2](SIMD[DType.uint8, 2](9, 250)))
    var xs: List[Int] = [5, 6]
    print(first(xs))
    var d: Dict[String, Int] = {"a": 1}
    print(pick(d, "a", 0), pick(d, "b", 7))

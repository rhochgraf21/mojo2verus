# Strided SIMD loads and stores through a pointer (`unsafe_strided_load[width=w](stride)`,
# `unsafe_strided_store[width=w](v, stride)`), and `~` on integer vectors. Each lane's slot must be in bounds
# (and initialized, for a load); a store needs a positive stride. The proof follows the values lane by lane.
from std.memory.alloc import alloc, dealloc, Layout


@requires(valid(p, n) and n <= 256)
@ensures(initialized(p, n))
@ensures(forall(Int, lambda k: implies(0 <= k and k < n, p[unsafe_offset=k] == k)))
def fill(p: Pointer[mut=True, UInt8, _], n: Int):
    for i in range(n):
        invariant(valid(p, n))
        invariant(initialized(p, i))
        invariant(forall(Int, lambda k: implies(0 <= k and k < i, p[unsafe_offset=k] == k)))
        p.unsafe_offset(i).unsafe_write(UInt8(i))


def main():
    var a = alloc(Layout[UInt8](count=24))
    var p = a.unsafe_ptr()
    fill(p, 24)
    var reds = p.unsafe_strided_load[width=8](3)  # slots 0, 3, ..., 21
    prove(reds[7] == 21)
    print(reds)
    p.unsafe_offset(1).unsafe_strided_store[width=8](~reds, 3)  # slots 1, 4, ..., 22
    prove(p[unsafe_offset=2] == 2)
    print(p[unsafe_offset=0], p[unsafe_offset=1], p[unsafe_offset=2], p[unsafe_offset=22], p[unsafe_offset=23])
    var back = p.unsafe_offset(1).unsafe_strided_load[width=4](6)  # slots 1, 7, 13, 19
    print(back, ~SIMD[DType.int8, 4](0, -1, 5, 127))
    dealloc(a^)

# expect-unverified
# `p.unsafe_bitcast[UInt32]()` of byte memory: a view reading and writing 4 bytes little-endian (the host order),
# with offsets in UInt32 steps. Functions that bitcast keep their allocations and pointer arguments as untracked
# memory (they never verify). Also: a foreign address (`unsafe_from_address`, not dereferenced here) and an
# opaque `unsafe_bitcast[NoneType]()` of a pointer to a place.
from std.memory.alloc import alloc, dealloc, Layout


def write_to_address(mmio_address: Int, value: Int32):
    var ptr = Pointer[Int32, MutUntrackedOrigin](unsafe_from_address=mmio_address)
    ptr.unsafe_store[volatile=True](value)


def sum_words(var ptr: Pointer[mut=False, UInt8, _], n: Int) -> Int:
    var words = ptr.unsafe_offset(1).unsafe_bitcast[UInt32]()
    var t = 0
    for i in range(n):
        t += Int(words[unsafe_offset=i])
    return t + Int(ptr[])


def main():
    var allocation = alloc(Layout[UInt8](count=9))
    var buf = allocation.unsafe_ptr()
    buf.unsafe_write(UInt8(7))
    buf.unsafe_offset(1).unsafe_bitcast[UInt32]().unsafe_write(UInt32(258))
    buf.unsafe_offset(5).unsafe_bitcast[UInt32]().unsafe_write(UInt32(0xFFFFFFFF))
    print(buf[unsafe_offset=1], buf[unsafe_offset=2], buf[unsafe_offset=8])
    var w = buf.unsafe_offset(1).unsafe_bitcast[UInt16]()
    print(w[], w[unsafe_offset=1], buf.unsafe_offset(5).unsafe_bitcast[Int32]()[])
    print(sum_words(buf, 2))
    dealloc(allocation^)
    var s = "text"
    var sp = Pointer(to=s)
    var opaque = sp.unsafe_bitcast[NoneType]()
    _ = opaque

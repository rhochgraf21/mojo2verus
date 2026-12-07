# verus-test: atomic_lib.rs::test_atomic_u8_smoke
# verus-expect: fail 1
from m2v import PAtomicU8, PermissionU8


def test():
    var perm = PermissionU8()
    var at = PAtomicU8(perm, 5)

    prove(perm.value() == 5)

    var l = at.load(perm)
    prove(l == 5)

    at.store(perm, 6)
    prove(perm.value() == 6)

    l = at.swap(perm, 9)
    prove(l == 6)
    prove(perm.value() == 9)

    l = at.fetch_add_wrapping(perm, 0xFF)
    prove(l == 9)
    prove(perm.value() == 8)

    l = at.fetch_sub_wrapping(perm, 0xFF)
    prove(l == 8)
    prove(perm.value() == 9)

    l = at.fetch_or(perm, 2)
    prove(l == 9)
    prove((UInt8(9) | UInt8(2)) == UInt8(11), by=bit_vector)
    prove(perm.value() == 11)

    l = at.fetch_and(perm, 6)
    prove(l == 11)
    prove((UInt8(11) & UInt8(6)) == UInt8(2), by=bit_vector)
    prove(perm.value() == 2)

    l = at.fetch_xor(perm, 3)
    prove(l == 2)
    prove((UInt8(2) ^ UInt8(3)) == UInt8(1), by=bit_vector)
    prove(perm.value() == 1)

    l = at.fetch_max(perm, 5)
    prove(l == 1)
    prove(perm.value() == 5)

    l = at.fetch_max(perm, 4)
    prove(l == 5)
    prove(perm.value() == 5)

    l = at.fetch_min(perm, 4)
    prove(l == 5)
    prove(perm.value() == 4)

    l = at.fetch_min(perm, 7)
    prove(l == 4)
    prove(perm.value() == 4)

    var r = at.compare_exchange_weak(perm, 5, 6)
    prove(not r)
    prove(perm.value() == 4)

    r = at.compare_exchange_weak(perm, 4, 6)
    prove((not r and perm.value() == 4) or (r and perm.value() == 6))

    at.store(perm, 4)
    prove(perm.value() == 4)

    r = at.compare_exchange(perm, 5, 6)
    prove(not r)
    prove(perm.value() == 4)

    r = at.compare_exchange(perm, 4, 6)
    prove(r)
    prove(perm.value() == 6)

    l = at.fetch_nand(perm, 3)
    prove(l == 6)
    assume(~(UInt8(6) & UInt8(3)) == UInt8(0xFD))
    prove(perm.value() == 0xFD)

    at.store(perm, 6)
    l = at.into_inner(perm^)
    prove(l == 6)
    prove(False)  # FAILS


def main():
    test()

# verus-test: atomic_lib.rs::test_atomic_u32_smoke
# verus-expect: fail 1
from m2v import PAtomicU32, PermissionU32


def test():
    var perm = PermissionU32()
    var at = PAtomicU32(perm, 5)

    prove(perm.value() == 5)

    var l = at.load(perm)
    prove(l == 5)

    at.store(perm, 6)
    prove(perm.value() == 6)

    l = at.swap(perm, 9)
    prove(l == 6)
    prove(perm.value() == 9)

    l = at.fetch_add_wrapping(perm, 0xFFFF_FFFF)
    prove(l == 9)
    prove(perm.value() == 8)

    l = at.fetch_sub_wrapping(perm, 0xFFFF_FFFF)
    prove(l == 8)
    prove(perm.value() == 9)

    l = at.fetch_or(perm, 2)
    prove(l == 9)
    prove((UInt32(9) | UInt32(2)) == UInt32(11), by=bit_vector)
    prove(perm.value() == 11)

    l = at.fetch_and(perm, 6)
    prove(l == 11)
    prove((UInt32(11) & UInt32(6)) == UInt32(2), by=bit_vector)
    prove(perm.value() == 2)

    l = at.fetch_xor(perm, 3)
    prove(l == 2)
    prove((UInt32(2) ^ UInt32(3)) == UInt32(1), by=bit_vector)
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
    prove(~(UInt32(6) & UInt32(3)) == UInt32(0xFFFF_FFFD), by=bit_vector)
    prove(perm.value() == 0xFFFF_FFFD)

    at.store(perm, 6)
    l = at.into_inner(perm^)
    prove(l == 6)
    prove(False)  # FAILS


def main():
    test()

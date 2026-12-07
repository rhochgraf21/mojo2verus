# verus-test: atomic_lib.rs::test_atomic_u64_smoke
# verus-expect: fail 1
from m2v import PAtomicU64, PermissionU64


def test():
    var perm = PermissionU64()
    var at = PAtomicU64(perm, 5)

    prove(perm.value() == 5)

    var l = at.load(perm)
    prove(l == 5)

    at.store(perm, 6)
    prove(perm.value() == 6)

    l = at.swap(perm, 9)
    prove(l == 6)
    prove(perm.value() == 9)

    l = at.fetch_add_wrapping(perm, 0xFFFF_FFFF_FFFF_FFFF)
    prove(l == 9)
    prove(perm.value() == 8)

    l = at.fetch_sub_wrapping(perm, 0xFFFF_FFFF_FFFF_FFFF)
    prove(l == 8)
    prove(perm.value() == 9)

    l = at.fetch_or(perm, 2)
    prove(l == 9)
    prove((UInt64(9) | UInt64(2)) == UInt64(11), by=bit_vector)
    prove(perm.value() == 11)

    l = at.fetch_and(perm, 6)
    prove(l == 11)
    prove((UInt64(11) & UInt64(6)) == UInt64(2), by=bit_vector)
    prove(perm.value() == 2)

    l = at.fetch_xor(perm, 3)
    prove(l == 2)
    prove((UInt64(2) ^ UInt64(3)) == UInt64(1), by=bit_vector)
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
    prove(~(UInt64(6) & UInt64(3)) == UInt64(0xFFFF_FFFF_FFFF_FFFD), by=bit_vector)
    prove(perm.value() == 0xFFFF_FFFF_FFFF_FFFD)

    at.store(perm, 6)
    l = at.into_inner(perm^)
    prove(l == 6)
    prove(False)  # FAILS


def main():
    test()

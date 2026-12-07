# verus-test: atomic_lib.rs::test_atomic_bool_smoke
# verus-expect: fail 1
from m2v import PAtomicBool, PermissionBool


def test():
    var perm = PermissionBool()
    var at = PAtomicBool(perm, False)

    prove(perm.value() == False)

    var l = at.load(perm)
    prove(l == False)

    at.store(perm, True)
    prove(perm.value() == True)

    l = at.swap(perm, False)
    prove(l == True)
    prove(perm.value() == False)

    # fetch_or

    l = at.fetch_or(perm, False)
    prove(l == False)
    prove(perm.value() == False)

    l = at.fetch_or(perm, True)
    prove(l == False)
    prove(perm.value() == True)

    l = at.fetch_or(perm, False)
    prove(l == True)
    prove(perm.value() == True)

    l = at.fetch_or(perm, True)
    prove(l == True)
    prove(perm.value() == True)

    # fetch_and

    l = at.fetch_and(perm, True)
    prove(l == True)
    prove(perm.value() == True)

    l = at.fetch_and(perm, False)
    prove(l == True)
    prove(perm.value() == False)

    l = at.fetch_and(perm, False)
    prove(l == False)
    prove(perm.value() == False)

    l = at.fetch_and(perm, True)
    prove(l == False)
    prove(perm.value() == False)

    # fetch_xor

    l = at.fetch_xor(perm, False)
    prove(l == False)
    prove(perm.value() == False)

    l = at.fetch_xor(perm, True)
    prove(l == False)
    prove(perm.value() == True)

    l = at.fetch_xor(perm, False)
    prove(l == True)
    prove(perm.value() == True)

    l = at.fetch_xor(perm, True)
    prove(l == True)
    prove(perm.value() == False)

    # fetch_nand

    l = at.fetch_nand(perm, False)
    prove(l == False)
    prove(perm.value() == True)

    l = at.fetch_nand(perm, False)
    prove(l == True)
    prove(perm.value() == True)

    l = at.fetch_nand(perm, True)
    prove(l == True)
    prove(perm.value() == False)

    l = at.fetch_nand(perm, True)
    prove(l == False)
    prove(perm.value() == True)

    # compare_exchange

    var r = at.compare_exchange_weak(perm, False, False)
    prove(not r)
    prove(perm.value() == True)

    r = at.compare_exchange_weak(perm, True, False)
    prove((not r and perm.value() == True) or (r and perm.value() == False))

    at.store(perm, False)
    prove(perm.value() == False)

    r = at.compare_exchange(perm, True, False)
    prove(not r)
    prove(perm.value() == False)

    r = at.compare_exchange(perm, False, True)
    prove(r)
    prove(perm.value() == True)

    l = at.into_inner(perm^)
    prove(l == True)
    prove(False)  # FAILS


def main():
    test()

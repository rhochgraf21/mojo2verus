# Permission atomics (m2v.PAtomic*, vstd atomic): every operation presents the permission, which records the
# value; compare_exchange reports success as a Bool.
from m2v import PAtomicU64, PermissionU64, PAtomicBool, PermissionBool


@requires(perm.patomic() == a.id() and perm.value() < 1000)
@ensures(perm.patomic() == a.id() and perm.value() == old(perm).value() + 1 and result == old(perm).value())
def incr(a: PAtomicU64, mut perm: PermissionU64) -> UInt64:
    return a.fetch_add(perm, 1)


def main():
    var p = PermissionU64()
    var a = PAtomicU64(p, 5)
    var x = a.load(p)
    prove(x == 5)
    var y = incr(a, p)
    prove(y == 5 and p.value() == 6)
    var ok = a.compare_exchange(p, 6, 10)
    prove(ok and p.value() == 10)
    var bad = a.compare_exchange(p, 6, 20)
    prove(not bad and p.value() == 10)
    var q = PermissionBool()
    var b = PAtomicBool(q, False)
    var was = b.swap(q, True)
    prove(not was and q.value())
    print(x, y, ok, bad, was, a.into_inner(p^), b.load(q))

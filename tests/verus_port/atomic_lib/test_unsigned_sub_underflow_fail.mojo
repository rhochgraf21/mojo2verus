# verus-test: atomic_lib.rs::test_unsigned_sub_underflow_fail
# verus-expect: fail 1
from m2v import PAtomicU32, PermissionU32


def do_nothing():
    var perm = PermissionU32()
    var at = PAtomicU32(perm, 5)

    _ = at.fetch_sub(perm, 6)  # FAILS


def main():
    do_nothing()

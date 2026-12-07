# verus-test: atomic_lib.rs::test_unsigned_add_overflow_fail
# verus-expect: fail 1
from m2v import PAtomicU32, PermissionU32


def do_nothing():
    var perm = PermissionU32()
    var at = PAtomicU32(perm, 0xF000_0000)

    _ = at.fetch_add(perm, 0xF000_0000)  # FAILS


def main():
    do_nothing()

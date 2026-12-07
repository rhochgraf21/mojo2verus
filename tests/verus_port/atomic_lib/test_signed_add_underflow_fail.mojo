# verus-test: atomic_lib.rs::test_signed_add_underflow_fail
# verus-expect: fail 1
from m2v import PAtomicI32, PermissionI32


def do_nothing():
    var perm = PermissionI32()
    var at = PAtomicI32(perm, -0x7000_0000)

    _ = at.fetch_add(perm, -0x7000_0000)  # FAILS


def main():
    do_nothing()

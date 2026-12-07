# expect-error: precondition not satisfied
# vstd's fetch_add requires no overflow (Mojo's wraps): use fetch_add_wrapping to state wrapping explicitly.
from m2v import PAtomicU8, PermissionU8


def main():
    var p = PermissionU8()
    var a = PAtomicU8(p, 250)
    print(a.fetch_add(p, 10))

# expect-error: precondition not satisfied
# An atomic is used only with its own permission (vstd: `perm.view().patomic == a.id()`).
from m2v import PAtomicU64, PermissionU64


def main():
    var p1 = PermissionU64()
    var a = PAtomicU64(p1, 1)
    var p2 = PermissionU64()
    var b = PAtomicU64(p2, 2)
    print(a.load(p2))

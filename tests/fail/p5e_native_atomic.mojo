# expect-error: std.atomic is not modeled directly
# Mojo's own Atomic has no permission or invariant to verify against: use m2v.PAtomic* / AtomicInvariant.
from std.atomic import Atomic


def main():
    var a = Atomic[Int64](0)
    _ = a.fetch_add(1)
    print(a.load())

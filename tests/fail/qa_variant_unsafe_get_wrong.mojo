# expect-stage: verus
# expect-error: precondition not satisfied
# expect-mojo: 11
# check-flags: --wrapping
# unsafe_get[T]() of a member that is not the active one: undefined in Mojo, an unprovable obligation here.
from std.utils import Variant


def main():
    var v = Variant[Int, Bool](3)
    print(v.unsafe_get[Bool]())

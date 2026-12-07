# check-flags: --wrapping
# Variant.unsafe_get[T]() (unchecked in Mojo; here the active member is an obligation, as for v[T]).
from std.utils import Variant


def main():
    var v = Variant[Int, Bool](3)
    var a = v.unsafe_get[Int]()
    print(a, v.isa[Int]())
    var w = Variant[Int, String](String("s"))
    print(w.unsafe_get[String]())

# expect-error: precondition not satisfied
from std.utils import Variant

comptime IB = Variant[Int, Bool]


def main():
    var v: IB = True
    var old = v.replace[Bool, Int](False)
    print(old)

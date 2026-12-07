# check-flags: --wrapping
# `-> ref[a, b] T`: a result whose origin is the union of two arguments (manual/values/lifetimes).
def pick_one(cond: Bool, ref a: String, ref b: String) -> ref[a, b] String:
    return a if cond else b


def larger(ref a: Int, ref b: Int) -> ref[a, b] Int:
    if a >= b:
        return a
    return b


def main():
    var s1 = String("first")
    var s2 = String("second")
    print(pick_one(True, s1, s2))
    print(pick_one(False, s1, s2))
    var x = 4
    var y = 9
    print(larger(x, y))
    print(larger(y, x))
    var t = larger(x, y) + 10
    print(t)

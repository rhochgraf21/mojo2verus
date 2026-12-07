# expect-stage: verus
# expect-mojo: 18
# Verified struct-keyed Dicts: a later assignment to an equal key replaces the value, so the old value is gone.
@fieldwise_init
struct Pt(Copyable, Equatable, Hashable, KeyElement):
    var x: Int
    var y: Int


def main() raises:
    var d = Dict[Pt, Int]()
    d[Pt(1, 2)] = 3
    d[Pt(1, 2)] = 7
    var v = d[Pt(1, 2)]
    print(v)
    # wrong: the first value was replaced
    var w = v
    prove(w == 3)

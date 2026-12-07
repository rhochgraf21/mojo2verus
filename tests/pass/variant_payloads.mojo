from std.utils import Variant


@fieldwise_init
struct Pt(Copyable):
    var x: Int
    var y: Int


comptime Shape = Variant[Pt, List[Int]]


@ensures(result >= 0)
@ensures(implies(s.isa[Pt](), result == 1))  # strengthened after tests/qa/mutate.py
@ensures(implies(s.isa[List[Int]](), result == len(s[List[Int]])))
def size(s: Shape) -> Int:
    if s.isa[Pt]():
        return 1
    return len(s[List[Int]])


@requires(s.isa[Pt]())
@requires(s[Pt].x < 1000 and s[Pt].x > -1000)
@ensures(result == s[Pt].x * 2)
def twice_x(s: Shape) -> Int:
    return s[Pt].x * 2


def main():
    var a = Shape(Pt(3, 4))
    var xs: List[Int] = [1, 2, 3]
    var b = Shape(xs^)
    print(size(a), size(b), twice_x(a))
    var c = b.copy()
    print(size(c))
    var p = a[Pt].copy()
    print(p.x, p.y)

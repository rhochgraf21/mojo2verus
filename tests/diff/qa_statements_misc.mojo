# check-flags: --wrapping
# Statement forms from the manual's examples:
# - `while case ... else` (the else runs once when the pattern stops matching, not after `break`)
# - `comptime match T:` with `case == Int:` / `case _:`, and `comptime if size_of[Int]() == 8`
# - `for var` / `for ref` over String and struct elements, `for a, b in` a List of tuples
# - `==` on List[String], `.value()` of an Optional struct, `p == Point(1, 1)` with Equatable's default

from std.sys import size_of


@fieldwise_init
struct Point(Copyable, Equatable, Writable):
    var x: Int
    var y: Int


def next_reading(mut xs: List[Int]) -> Optional[Int]:
    if len(xs) == 0:
        return None
    return xs.pop(0)


def kind[T: AnyType]() -> String:
    comptime match T:
        case == Int:
            return "integer"
        case == String:
            return "string"
        case _:
            return "other"


@partial
def main():
    var readings: List[Int] = [18, 22, 25]
    var else_runs = 0
    while case .Some(t) = next_reading(readings):
        print("reading", t)
    else:
        else_runs += 1
    var more: List[Int] = [1, 99, 3]
    while case .Some(t) = next_reading(more):
        if t == 99:
            break
    else:
        else_runs += 10
    print("else runs:", else_runs, len(more))
    print(kind[Int](), kind[String](), kind[Bool]())
    comptime if size_of[Int]() == 8:
        print("64-bit")
    else:
        print("other")
    var names: List[String] = ["a", "b"]
    for var n in names:
        n = n + "!"
        print(n)
    print(names == ["a", "b"])
    for ref n in names:
        n = n + "?"
    print(names == ["a?", "b?"], names != ["a", "b"])
    var pts: List[Point] = [Point(1, 2), Point(3, 4)]
    for ref p in pts:
        p.y += 1
    print(pts[0].y, pts[1].y)
    for a, b in [(1, 2), (3, 4)]:
        print(a * b)
    var o = Optional(Point(1, 1))
    if o:
        print(o.value().x, o.value() == Point(1, 1))

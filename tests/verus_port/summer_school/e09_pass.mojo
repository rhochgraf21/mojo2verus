# verus-test: summer_school.rs::e09_pass
# verus-expect: ok
# Verus `int` fields are `Int` (Mojo structs cannot hold spec ints); struct equality is Structural (==).
@fieldwise_init
struct Point(Copyable, Equatable):
    var x: Int
    var y: Int


@spec
def subtract_points(tip: Point, tail: Point) -> Point:
    return Point(tip.x - tail.x, tip.y - tail.y)


@proof
def point_arithmetic():
    var a = ghost(Point(1, 13))
    var b = ghost(Point(2, 7))
    prove(subtract_points(a, b) == Point(-1, 6))

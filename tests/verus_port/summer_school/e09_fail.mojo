# verus-test: summer_school.rs::e09_fail
# verus-expect: fail 1
@fieldwise_init
struct Point(Copyable, Equatable):
    var x: Int
    var y: Int


@spec
def subtract_points(tip: Point, tail: Point) -> Point:
    return Point(tip.x - tail.x, tip.y - tail.x)


@proof
def point_arithmetic():
    var a = ghost(Point(1, 13))
    var b = ghost(Point(2, 7))
    prove(subtract_points(a, b) == Point(-1, 6))  # FAILS

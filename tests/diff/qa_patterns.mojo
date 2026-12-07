# General patterns: value (`== e`, and `{...}`: the subject compared with a value of its type), tuples, struct
# fields, nested `.Some(...)`, list
# patterns with `*rest`, `as`, `ref`/`var` binders, guards, `if case` / `elif case`.


@fieldwise_init
struct Point(ImplicitlyCopyable, Equatable):
    var x: Int
    var y: Int

    def __eq__(self, other: Self) -> Bool:
        return self.x == other.x and self.y == other.y


def compare_to(sample: Int, threshold: Int) -> String:
    match sample:
        case == threshold:
            return "at threshold"
        case _:
            return "off threshold"


def quadrant(x: Int, y: Int) -> String:
    match x > 0, y > 0:
        case True, True:
            return "I"
        case False, True:
            return "II"
        case False, False:
            return "III"
        case True, False:
            return "IV"


def origin(p: Point) -> String:
    match p:
        case Point(x=0, y=0):
            return "origin"
        case {1, 1}:
            return "unit"
        case Point(x=x, y=y) if x == y:
            return String("diagonal ", x)
        case _:
            return "elsewhere"


def marker(m: Optional[Point]) -> String:
    match m:
        case .Some(Point(x=0, y=0)):
            return "at origin"
        case .Some(Point(x=x, y=y)) if x == y:
            return "on diagonal"
        case .None:
            return "none"
        case _:
            return "off"


def summarize(samples: List[Int]) -> String:
    match samples:
        case []:
            return "empty"
        case [first, *middle, last]:
            return String(first, " ", len(middle), " ", last)
        case _:
            return "single"


def describe(code: Int) -> String:
    match code:
        case 404 as c:
            return String("missing ", c)
        case 200 | 201:
            return "ok"
        case v if v >= 500:
            return "server"
        case _:
            return "other"


def pick(primary: Optional[Int], backup: Optional[Int]) -> Int:
    if case .Some(r) = primary:
        return r
    elif case .Some(r) = backup:
        return r
    return -1


def main():
    print(compare_to(10, 10), compare_to(3, 10), quadrant(1, 1), quadrant(-1, 2), quadrant(-1, -1), quadrant(2, -3))
    print(origin(Point(0, 0)), origin(Point(1, 1)), origin(Point(4, 4)), origin(Point(1, 2)))
    print(marker(Point(0, 0)), marker(Point(3, 3)), marker(None), marker(Point(1, 2)))
    print(summarize([]), summarize([7]), summarize([1, 2]), summarize([1, 2, 3, 4]))
    print(describe(404), describe(201), describe(503), describe(7))
    print(pick(5, 6), pick(None, 6), pick(None, None))

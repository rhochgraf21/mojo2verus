# expect-error: postcondition not satisfied
# The comprehension keeps x > 0, not x >= 0: the exact spec catches the off-by-one.
@ensures(result == filter(xs, lambda x: x >= 0))
def positives(xs: List[Int]) -> List[Int]:
    var r: List[Int] = [v for v in xs if v > 0]
    return r^

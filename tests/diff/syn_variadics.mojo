# Variadic parameters (`*values: Int`): a read-only list of the remaining positional arguments; parameters after it
# are keyword-only. The bare `*` marker makes the following parameters keyword-only.
@wrapping
def total(*values: Int) -> Int:
    var s = 0
    for v in values:
        s += v
    return s


@wrapping
def count_and_first(label: String, *xs: Int, scale: Int = 1) -> Int:
    if len(xs) == 0:
        return 0
    return len(xs) * 100 + xs[0] * scale


@wrapping
def kw_only(a: Int, *, b: Int) -> Int:
    return a - b


def main():
    print(total(), total(5), total(1, 2, 3))
    print(count_and_first("a"), count_and_first("b", 7), count_and_first("c", 4, 5, 6, scale=2))
    print(kw_only(9, b=4))

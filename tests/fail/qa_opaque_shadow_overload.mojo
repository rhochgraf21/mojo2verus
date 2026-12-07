# expect-stage: translate
# expect-error: Mojo may select an overload the translator does not model
# check-flags: --wrapping
# Counter has `__init__(out self, ref iterable)`, which the translator leaves out. With one argument Mojo may pick
# it (here it does), so the call is rejected rather than resolved to `__init__(*values)`.
from std.collections import Counter


def main() raises:
    var xs: List[Int] = [1, 1, 2]
    var c = Counter[Int](xs)
    print(c[1])

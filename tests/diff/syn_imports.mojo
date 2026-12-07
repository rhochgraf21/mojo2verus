# Import forms: `import *`, `import module`, imports inside a function, and imports of unmodeled names that are
# never used (accepted: an unmodeled imported name is rejected only where it is used). A module-level definition
# shadows a name of `import *` (`clamp` below is the user's, not std.math's), as in Mojo.
from std.collections import *
from std.math import *
from std.testing import assert_equal
import std.math
from std.collections import Dict, Deque


def clamp(x: Int) -> Int:
    return 7


def distinct(xs: List[Int]) -> Int:
    from std.collections import Set
    var s = Set[Int]()
    for x in xs:
        s.add(x)
    return len(s)


def main():
    var d = Dict[Int, Int]()
    d[1] = 2
    print(distinct([1, 2, 2, 3]), len(d), clamp(3), min(4, 5))

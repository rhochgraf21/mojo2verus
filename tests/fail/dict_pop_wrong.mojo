# expect-error: postcondition not satisfied
from std.collections import Dict


@requires(k in d)
@ensures(result == 0)
def take(mut d: Dict[Int, Int], k: Int) raises -> Int:
    return d.pop(k)

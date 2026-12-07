# expect-stage: verus
# expect-error: precondition not satisfied
# expect-mojo: 9
# check-flags: --wrapping
# divmod(Int.MIN, -1): the floor division overflows; even under wrapping semantics it stays an obligation.
def f(a: Int, b: Int) -> Int:
    if b == 0:
        return 0
    var q = divmod(a, b)
    return q[0]


def main():
    print(f(7, 2))

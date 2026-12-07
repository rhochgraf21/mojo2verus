# expect-error: precondition not satisfied
# A lambda requires that its own expression is safe; `apply` cannot promise that without f.requires(x).
@requires(-100 < x and x < 100)
def apply_closure(f: Some[def(Int) -> Int], x: Int) -> Int:
    return f(x)


def main():
    var k = Int.MAX
    var lam = lambda (z: Int) -> Int: z + k
    print(apply_closure(lam, 3))

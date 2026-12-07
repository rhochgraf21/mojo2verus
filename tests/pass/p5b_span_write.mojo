# A mutable Span argument: the callee writes inside its window; the frame (everything outside the window is
# unchanged) is automatic, so the caller keeps its other facts.
@ensures(forall(Int, lambda j: implies(0 <= j and j < len(s), s[j] == v)))
def fill_with(s: Span[mut=True, Int, _], v: Int):
    for i in range(len(s)):
        invariant(forall(Int, lambda j: implies(0 <= j and j < i, s[j] == v)))
        s[i] = v


@ensures(len(s) == len(old(s)))
@ensures(forall(Int, lambda j: implies(0 <= j and j < len(s), s[j] == old(s)[j] + 1)))
@requires(forall(Int, lambda j: implies(0 <= j and j < len(s), s[j] < 100)))
def bump(s: Span[mut=True, Int, _]):
    for i in range(len(s)):
        invariant(forall(Int, lambda j: implies(0 <= j and j < i, s[j] == old(s)[j] + 1)))
        invariant(forall(Int, lambda j: implies(i <= j and j < len(s), s[j] == old(s)[j])))
        s[i] += 1


def main():
    var xs: List[Int] = [1, 2, 3, 4, 5, 6]
    fill_with(xs[2:4], 7)
    prove(xs[0] == 1 and xs[1] == 2 and xs[2] == 7 and xs[3] == 7 and xs[4] == 5 and len(xs) == 6)
    bump(xs[4:])
    prove(xs[4] == 6 and xs[5] == 7 and xs[3] == 7)
    var sub = xs[0:2]
    sub[1] = 20
    prove(xs[1] == 20)
    print(xs[0], xs[1], xs[2], xs[3], xs[4], xs[5])

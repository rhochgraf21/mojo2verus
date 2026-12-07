# expect-error: must be mutable
# A read-only Span argument cannot be written (Mojo rejects it; the translator would too: no mutable base).
def set0(s: Span[Int, _]):
    s[0] = 1


def main():
    var xs: List[Int] = [1, 2]
    set0(xs)
    print(xs[0])

# expect-error: precondition not satisfied
# Indexing a Span outside its window aborts in Mojo (even when the base list is long enough).
def main():
    var xs: List[Int] = [1, 2, 3, 4, 5]
    var s = xs[1:3]
    print(s[2])

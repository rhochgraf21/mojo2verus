# expect-stage: mojo
# Mojo itself rejects this (List is not implicitly copyable); the oracle catches it before translation.
def f():
    var xs: List[Int] = [1]
    var ys = xs
    _ = ys^

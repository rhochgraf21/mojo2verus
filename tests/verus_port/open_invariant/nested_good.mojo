# verus-test: open_invariant.rs::nested_good
# verus-expect: ok
# The generic `B: InvariantPredicate<A, u8>` is instantiated with `inv(k, v) = v == k` (Mojo has no predicate
# type parameter), so `i.inv(c)` is `i.constant() == c`; the `u8` token is a `@ghost` struct `U8Tok`
# (invariant contents must be tokens) and `proof { inner = c; }` is `inner.set(c)`.
from m2v import AtomicInvariant, open_atomic_invariant


@ghost
struct U8Tok(Movable, Defaultable):
    var v: UInt8

    @ensures(self.v == v)
    def __init__(out self, v: UInt8 = 0):
        self.v = v

    @ensures(self.v == v)
    def set(mut self, v: UInt8):
        self.v = v


@spec
def pred(k: Int, t: U8Tok) -> Bool:
    return t.v == k


@requires(i.constant() == 0 and j.constant() == 1 and i.namespace() == 0 and j.namespace() == 1)
def nested_good(i: AtomicInvariant[Int, U8Tok, "pred"], j: AtomicInvariant[Int, U8Tok, "pred"]):
    with open_atomic_invariant(i) as inner:
        inner.set(0)
        with open_atomic_invariant(j) as inner_j:  # Verus shadows `inner`
            inner_j.set(1)


def main():
    pass

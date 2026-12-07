# verus-test: open_invariant.rs::continue_early
# verus-expect: reject
# The generic `B: InvariantPredicate<A, u8>` is instantiated with `inv(k, v) = v == k` (Mojo has no predicate
# type parameter), so `i.inv(c)` is `i.constant() == c`; the `u8` token is a `@ghost` struct `U8Tok`
# (invariant contents must be tokens) and `proof { inner = c; }` is `inner.set(c)`.
# Verus: "invariant block might exit early" (the Verus case body is a `break`, like break_early).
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


def blah(i: AtomicInvariant[Int, U8Tok, "pred"]):
    var idx = 0
    while idx < 5:
        with open_atomic_invariant(i) as inner:
            break


def main():
    pass

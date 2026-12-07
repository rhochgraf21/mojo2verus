# verus-test: open_invariant.rs::inv_fail
# verus-expect: fail 1
# The generic `B: InvariantPredicate<A, u8>` is instantiated with `inv(k, v) = v == k` (Mojo has no predicate
# type parameter), so `i.inv(c)` is `i.constant() == c`; the `u8` token is a `@ghost` struct `U8Tok`
# (invariant contents must be tokens) and `proof { inner = c; }` is `inner.set(c)`.
# Verus reports the failure as "Cannot show invariant holds at end of block" (a verification error, `// FAILS`).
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


@ghost
struct Foo(Movable):
    def __init__(out self):
        pass


def X(i: AtomicInvariant[Int, U8Tok, "pred"]):
    with open_atomic_invariant(i) as inner:  # FAILS
        var x = Foo()
        var x2 = Foo()  # Verus shadows `let tracked x` (Mojo has no shadowing)
        inner.set(0)


def main():
    pass

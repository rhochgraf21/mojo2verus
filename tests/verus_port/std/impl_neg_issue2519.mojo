# verus-test: std.rs::impl_neg_issue2519
# verus-expect: ok
# `enum B { True, False }` is a struct with a Bool tag; `impl Neg` is `__neg__` (Mojo's unary `-`);
# NegSpecImpl's exact `neg_spec` is the method's exact postcondition.
@fieldwise_init
struct B(Copyable, ImplicitlyCopyable, Equatable):
    var is_true: Bool

    @ensures(implies(self.is_true, not result.is_true) and implies(not self.is_true, result.is_true))
    def __neg__(self) -> B:
        if self.is_true:
            return B(False)
        return B(True)

    def __eq__(self, other: B) -> Bool:
        return self.is_true == other.is_true


def main():
    var c1 = B(True).__neg__()
    prove(c1 == B(False))
    var c2 = -B(True)
    prove(c2 == B(False))

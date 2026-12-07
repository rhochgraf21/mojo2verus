# verus-test: regression.rs::impl_of_partialeq_ignored_regression_1466
# verus-expect: fail 1
@fieldwise_init
struct A(Copyable):
    var f0: UInt8

    @ensures(self.f0 != other.f0)
    def __eq__(self, other: A) -> Bool:
        prove(False)  # FAILS
        return self.f0 == other.f0

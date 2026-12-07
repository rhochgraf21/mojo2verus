# verus-test: mut_refs.rs::two_phase_vec
# verus-expect: reject
# `j: &mut Vec<X>` -> `mut j: List[X]`; `mut_ref_future(self)` / `mut_ref_current(self)` -> `self` / `old(self)`.
@fieldwise_init
struct X(Copyable):
    var a: UInt64
    var b: UInt64

    @ensures(self == X(a=x, b=old(self).a))
    def method_call(mut self, x: UInt64):
        self.b = self.a
        self.a = x


def test_vec(mut j: List[X]):
    # j[0] is actually a call to index_mut, which disrupts the possibility of a two-phase borrow.
    j[0].method_call(j[0].a)

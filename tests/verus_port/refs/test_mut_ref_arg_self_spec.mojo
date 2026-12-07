# verus-test: refs.rs::test_mut_ref_arg_self_spec
# verus-expect: reject
# (`#[verifier::spec]` on the struct has no Mojo counterpart; the rejected part is the `mut self` spec fn.)
@fieldwise_init
struct Value(Copyable, Movable):
    var v: UInt64

    @spec
    def add1(mut self):
        var v = self.v
        self = Value(v + 1)

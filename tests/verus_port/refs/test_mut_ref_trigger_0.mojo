# verus-test: refs.rs::test_mut_ref_trigger_0
# verus-expect: ok
# The `external_body` struct is a fieldless struct; the `external_body` spec fn `index` is an `@opaque`
# spec method that is never revealed (uninterpreted). `nat` binder -> `int` binder guarded by `j >= 0`.
@fieldwise_init
struct A(Copyable, Movable):
    pass

    @spec
    @opaque
    def index(self, i: nat) -> nat:
        return 0


@ensures(forall(Int, lambda j: implies(j >= 0, a.index(j) == old(a).index(j) + 1)))
def add1(mut a: A, i: UInt):
    assume(False)

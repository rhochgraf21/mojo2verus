# verus-test: traits.rs::proof_fn_spec_self
# verus-expect: fail 1
trait Bar:
    @proof
    def bar(self, other: Self):
        ...


@proof
def consume[V: AnyType](v: V):
    pass


@fieldwise_init
struct X(Bar):
    @proof
    def bar(self, other: Self):
        use_lemma(consume(self))
        use_lemma(consume(self))


trait Qux:
    @proof
    @ensures(self != other)  # FAILS
    def bar(self, other: Self):
        ...


@fieldwise_init
struct Y(Qux, Equatable):
    var some_int: UInt8

    @proof
    def bar(self, other: Self):
        pass

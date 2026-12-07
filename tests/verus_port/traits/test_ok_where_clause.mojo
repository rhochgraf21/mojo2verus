# verus-test: traits.rs::test_ok_where_clause
# verus-expect: ok
trait Tr:
    @spec
    def f(self) -> Bool:
        ...


@spec
def not_f[S: Tr](x: S) -> Bool:
    return not x.f()


@proof
@requires(implies(x.f(), y.f()))
@ensures(implies(not_f(y), not_f(x)))
def foo[S: Tr](x: S, y: S):
    pass


struct Bar[X: Tr & Movable & Deinitable]:
    var x: Self.X

    @spec
    def bar_not_f(self) -> Bool:
        return not_f(self.x)

    @staticmethod
    @proof
    @requires(implies(bar1.x.f(), bar2.x.f()))
    @ensures(implies(not_f(bar2.x), not_f(bar1.x)))
    def easy_lemma(bar1: Self, bar2: Self):
        pass

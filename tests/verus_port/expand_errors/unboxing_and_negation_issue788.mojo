# verus-test: expand_errors.rs::unboxing_and_negation_issue788
# verus-expect: fail 1
# `--expand-errors` notes are not compared.
trait Tr:
    @spec
    def stuff(self) -> Bool:
        ...

    @spec
    def stuff2(self) -> Bool:
        ...


@spec
def hi[T: Tr](t: T) -> Bool:
    return t.stuff() and not t.stuff2()


@proof
def test[T: Tr](t: T):
    prove(hi(t))  # FAILS

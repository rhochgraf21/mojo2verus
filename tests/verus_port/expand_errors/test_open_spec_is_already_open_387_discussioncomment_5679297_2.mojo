# verus-test: expand_errors.rs::test_open_spec_is_already_open_387_discussioncomment_5679297_2
# verus-expect: fail 1
# `--expand-errors` notes are not compared; `mod X` omitted (Mojo has no inline modules); `_temp: ()` dropped.
trait T:
    @spec
    def foo(self) -> Bool:
        ...


@fieldwise_init
struct Z(T):
    @spec
    def foo(self) -> Bool:
        return False


def f():
    var z = Z()
    prove(z.foo())  # FAILS

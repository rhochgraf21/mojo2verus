# verus-test: expand_errors.rs::test_requires_resolved_trait_fn
# verus-expect: fail 1
# `--expand-errors` notes are not compared; `mod X` omitted (Mojo has no inline modules); `_temp: ()` dropped.
trait T:
    @requires(False)
    def foo(self):
        ...


@fieldwise_init
struct Z(T):
    def foo(self):
        pass


def f():
    var z = Z()
    z.foo()  # FAILS

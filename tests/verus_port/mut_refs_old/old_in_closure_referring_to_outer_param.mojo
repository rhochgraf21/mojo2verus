# verus-test: mut_refs_old.rs::old_in_closure_referring_to_outer_param
# verus-expect: fail 1
# Verus closures see the captured parameter as a snapshot taken at closure creation (the closure body is
# ghost-only, so nothing is captured at run time) -> nested `def`s with a by-value capture `{var x}`.
@requires(x == 0)
def test(mut x: UInt64):
    x = 5

    @requires(old(x) == 0)
    def clos() {var x}:
        prove(old(x) == 0)

    prove(old(x) == 0)
    clos()


@requires(x == 0)
def test2(mut x: UInt64):
    x = 5

    @requires(x == 5)
    def clos() {var x}:
        prove(x == 5)

    clos()


@requires(x == 0)
def test3(mut x: UInt64):
    @requires(x == 5)
    def clos() {var x}:
        prove(x == 5)

    x = 5

    clos()  # FAILS

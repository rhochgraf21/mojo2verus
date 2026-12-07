# verus-test: expand_errors.rs::test_forall_requiring_type_invariants
# verus-expect: fail 1
# `--expand-errors` notes are not compared.
@spec
@trusted
def stuff(i: nat) -> Bool:
    ...


@spec
@trusted
def bar() -> Bool:
    ...


@spec
def foo() -> Bool:
    return forall(nat, lambda i: stuff(i)) and bar()


@requires(forall(nat, lambda i: stuff(i)))
def test():
    prove(foo())  # FAILS

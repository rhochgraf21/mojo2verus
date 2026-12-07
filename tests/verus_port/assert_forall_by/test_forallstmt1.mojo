# verus-test: assert_forall_by.rs::test_forallstmt1
# verus-expect: ok
# `assert(e) by { reveal(f1); }` is `prove(e, by=reveal(f1))`; `assert forall|x| P by { reveal(f1); }` is
# `prove(forall(Int, lambda x: P), by=reveal(f1))` (the body only reveals, so it does not need `x`).
@spec
@opaque
def f1(i: int) -> int:
    return i + 1


def forallstmt_test():
    prove(forall(Int, lambda x: f1(x) > x), by=reveal(f1))
    prove(f1(3) > 3)


def forallstmt_test_inference():
    prove(forall(Int, lambda x: f1(x) > x), by=reveal(f1))
    prove(f1(3) > 3)


@proof
def no_consume(x: Bool):
    pass


# `#[verifier::proof] x: bool` (a proof-mode parameter) becomes a plain parameter.
def forallstmt_proof_var_allowed_as_spec(x: Bool):
    prove(forall(Int, lambda i: f1(i) == f1(i)), by=no_consume(x))

# verus-test: examples/basic_failure.rs
# verus-expect: fail 3
@ensures(result == 1)
def fail_a_post_expr() -> UInt64:
    return 0


@ensures(r == 1)
def fail_a_post_stmt(mut r: UInt64):
    r = 0


@proof
def external_span(s: List[nat]):
    prove(s[0] == 0)

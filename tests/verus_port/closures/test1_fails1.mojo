# verus-test: closures.rs::test1_fails1
# verus-expect: fail 1
# `spec_fn(u32, u64) -> bool` parameters become function-typed parameters of proof functions;
# the closure argument is a lambda.
@proof
@ensures(result == f(10, 20))
def takefun(f: def(UInt32, UInt64) -> Bool) -> Bool:
    var b: Bool = f(10, 20)
    return b


@proof
def testtake():
    var b: Bool = takefun(lambda (x: UInt32, y: UInt64) -> Bool: UInt64(x) < y)
    prove(not b)  # FAILS

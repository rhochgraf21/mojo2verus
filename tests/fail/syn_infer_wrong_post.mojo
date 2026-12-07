# expect-error: postcondition not satisfied
# A wrong postcondition of a DType-generic function fails in the instantiation inferred from the argument.
@requires(x > 0 and x < 50)
@ensures(result == x)
def twice[dtype: DType](x: Scalar[dtype]) -> Scalar[dtype]:
    return x + x


def main():
    print(twice(Int8(3)))

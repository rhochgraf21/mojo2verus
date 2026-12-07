# expect-error: postcondition not satisfied
@fieldwise_init
struct E(Copyable):
    var code: Int


@ensures_err(error.code == 1)
def f(x: Int) raises E -> Int:
    if x < 0:
        raise E(2)
    return x

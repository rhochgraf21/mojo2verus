@fieldwise_init
struct ParseErr(Copyable):
    var code: Int


@ensures(result == x)
@raises_if(x < 0)
def checked(x: Int) raises -> Int:
    if x < 0:
        raise "negative"
    return x


@ensures(result == 2 * x)
@ensures_err(implies(x > 1000, error.code == 7))
@raises_if(x > 1000 or x < -1000)
def doubled(x: Int) raises ParseErr -> Int:
    if x > 1000:
        raise ParseErr(7)
    if x < -1000:
        raise ParseErr(8)
    return x + x


@requires(-500 < x and x < 500)
@ensures(result == x + 1)
def chain(x: Int) raises -> Int:
    var y = checked(x * 0 + 5)
    prove(y == 5)
    return x + 1


def main() raises:
    print(chain(3))
    try:
        _ = checked(-1)
    except e:
        print("caught", e)

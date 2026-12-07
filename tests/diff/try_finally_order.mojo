@requires(x < 1000)
def may_fail(x: Int) raises -> Int:
    if x < 0:
        raise "neg"
    return x * 2


@requires(x < 1000)
def run(x: Int) -> Int:
    try:
        print("body", x)
        var y = may_fail(x)
        print("after call", y)
        if x == 3:
            return 100
    except e:
        print("handler", e)
        return -1
    else:
        print("else")
    finally:
        print("finally", x)
    print("after try")
    return x


@requires(x < 1000)
def reraise(x: Int) raises -> Int:
    try:
        return may_fail(x)
    except e:
        print("logging", e)
        raise e
    finally:
        print("cleanup")


def main() raises:
    for x in range(-1, 5, 2):
        print("run ->", run(x))
    print(reraise(2))
    try:
        _ = reraise(-5)
    except e:
        print("outer caught", e)

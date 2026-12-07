# expect-stage: translate
# expect-error: whose last use is inside `try`
# A value with a destructor whose last use is inside `try` (not by a transfer in its first statement): where
# Mojo destroys it on the error path is not modeled, so the translation is rejected.
@fieldwise_init
struct Noisy(Movable):
    var v: Int

    def __deinit__(deinit self):
        print("destroy", self.v)


def risky(x: Int) raises -> Int:
    if x > 1:
        raise Error("big")
    return x


def main():
    var n = Noisy(2)
    try:
        print(risky(n.v))
    except e:
        print("caught", e)
    print("end")

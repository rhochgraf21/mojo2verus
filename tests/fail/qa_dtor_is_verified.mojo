# expect-stage: verus
# expect-mojo: 12
# A destructor is ordinary verified code that runs at the value's last use: here it overflows for the value
# `main` destroys, so the program must not verify.
@fieldwise_init
struct Counter(Movable):
    var n: UInt8

    def __deinit__(deinit self):
        var total: UInt8 = 200
        # the destructor of Counter(100) overflows
        total += self.n
        print(total)


def main():
    var c = Counter(100)
    print(c.n)

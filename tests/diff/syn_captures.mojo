# check-flags: --wrapping
# Capture lists of nested functions: default conventions (`{imm}`, `{mut}`, `{var}`: every free variable of the
# body), by-value snapshots of non-trivial values (`var label`: later changes outside do not reach the closure),
# transfer (`var data^`), and a capture list after `raises`.
def outer(x: Int) -> Int:
    def inner() {imm} -> Int:
        return x + 1

    return inner()


def main() raises:
    var config = "prod"
    var count = 0
    var label = "run-1"

    def process() {imm config, mut count, var label}:
        count += 1
        print(config, count, label)

    process()
    label = "run-2"
    process()

    var a = 1
    var b = 2
    var z = "snapshot"

    def mixed() {mut, var z}:
        a += 10
        b += 20
        print(a, b, z)

    mixed()
    z = "changed"
    mixed()
    print(a, b, z)

    var data: List[Int] = [1, 2, 3]

    def take_data() {var data^}:
        print(len(data))

    take_data()

    var y = 2

    def divide(v: Int) raises {var y} -> Int:
        if y <= 0:
            raise Error("divide by zero")
        return v // y

    print(divide(10), outer(4))

    var p = 10
    var q = 20

    def snap() {var} -> Int:
        return p + q

    p = 0
    q = 0
    print(snap())

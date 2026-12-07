# check-flags: --wrapping
# Function values from the manual's examples:
# - a function-typed argument (`action: def() thin raises E -> Int`), bound at compile time per function
#   passed; E is the function's error type (Never when it does not raise, so the call needs no `try`)
# - `greet: G` with `G: def(String) -> None`, called with a closure that captures by `mut`
# - generic nested defs (`double[T]`), legacy `@__parameter` closures, `var alias = closure`
# - `comptime times_ten = multiplier[10]`, an int literal assigned to a Float64


@fieldwise_init
struct NetErr(Copyable, Writable):
    var code: Int

    def write_to(self, mut writer: Some[Writer]):
        writer.write("NetErr(", self.code, ")")


def run_action[E: AnyType](action: def() thin raises E -> Int) raises E -> Int:
    return action()


def fetch() raises NetErr -> Int:
    raise NetErr(404)


def value() -> Int:
    return 99


def apply_twice(f: def(Int) thin -> Int, x: Int) -> Int:
    return f(f(x))


def inc(x: Int) -> Int:
    return x + 1


def multiplier[factor: Int](x: Int) -> Int:
    return x * factor


def use_closure[func: def(Int) capturing[_] -> Int](num: Int) -> Int:
    return func(num)


def main():
    try:
        _ = run_action(fetch)
    except e:
        print("failed:", e)
    print(run_action(value), apply_twice(inc, 5))

    var results = List[String]()

    def greet_all[G: def(String) -> None](names: List[String], greet: G):
        for n in names:
            greet(n)

    var names: List[String] = ["Ann", "Bo"]
    var greeting = "Hi"

    def greeter(name: String) {imm greeting, mut results}:
        results.append(greeting + " " + name)

    greet_all(names, greeter)
    if len(results) == 2:
        print(len(results), results[0], results[1])

    def double[T: Intable](x: T) {} -> Int:
        return Int(x) * 2

    print(double[Int](5), double(UInt8(4)))

    var base = 10

    @__parameter
    def add(i: Int) -> Int:
        return base + i

    print(use_closure[add](2))

    var label = "s1"

    def tag() {var^} -> String:
        return label

    var also = tag
    print(tag(), also())

    comptime times_ten = multiplier[10]
    print(times_ten(3))
    var t: Float64 = 1.5
    t = 22
    print(t)

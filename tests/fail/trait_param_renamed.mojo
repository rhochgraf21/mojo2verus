# expect-error: postcondition not satisfied
# The trait's spec says the result is the FIRST argument. The impl swaps the parameter names and returns its
# first argument, which it calls `b`. Inherited specs are bound by position, so `result == a` means "result is
# the first argument" here, and the impl's `return a` (the second argument) must fail.
trait Pick:
    @ensures(result == a)
    def pick(self, a: Int, b: Int) -> Int:
        ...


@fieldwise_init
struct Second(Pick):
    def pick(self, b: Int, a: Int) -> Int:
        return a


def main():
    var s = Second()
    print(s.pick(1, 2))

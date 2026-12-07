# verus-test: examples/guide/traits.rs
# verus-expect: ok
# Partial port. Omitted: trait Distance (spec and proof functions as trait members) and trait
# Reducer (`default_ensures`, which has no Mojo counterpart). Stack's closed `view` is its List
# field; `final(self)@ == old(self)@.push(val)` is stated elementwise.
trait Compressor:
    @ensures(result <= input)
    def compress(self, input: UInt64) -> UInt64:
        ...


@fieldwise_init
struct HalfCompressor(Compressor, Copyable):
    @ensures(result == input // 2)
    def compress(self, input: UInt64) -> UInt64:
        return input // 2


def compress_generic[C: Compressor](c: C, x: UInt64):
    var r = c.compress(x)
    prove(r <= x)


def compress_concrete(c: HalfCompressor, x: UInt64):
    var r = c.compress(x)
    prove(r <= x)
    prove(r == x // 2)


trait Bounded:
    @requires(lo <= hi)
    @ensures(lo <= result and result <= hi)
    def clamp(self, val: UInt64, lo: UInt64, hi: UInt64) -> UInt64:
        ...


@fieldwise_init
struct Saturate(Bounded, Copyable):
    @ensures(result == (lo if val < lo else (hi if val > hi else val)))
    def clamp(self, val: UInt64, lo: UInt64, hi: UInt64) -> UInt64:
        if val < lo:
            return lo
        elif val > hi:
            return hi
        return val


struct Stack:
    var data: List[UInt64]

    def __init__(out self):
        self.data = []

    @ensures(len(self.data) == len(old(self.data)) + 1)
    @ensures(forall(int, lambda i: implies(0 <= i and i < len(old(self.data)), self.data[i] == old(self.data)[i])))
    @ensures(self.data[len(self.data) - 1] == val)
    def push(mut self, val: UInt64):
        self.data.append(val)

    @ensures(iff(result, len(self.data) == 0))
    def is_empty(self) -> Bool:
        return len(self.data) == 0

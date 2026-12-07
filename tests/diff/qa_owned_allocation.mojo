# An Allocation owned by a struct field, used through `unsafe_span()`: a verified region (lifetimes.owned_allocations).
# Proofs see its length, which cells are initialized (`initialized(...)`) and their values.
from std.memory import Allocation, Layout, alloc, dealloc


struct Tally(Movable):
    var counts: Allocation[Int64]
    var n: Int

    @requires(0 <= buckets)
    @ensures(len(self.counts) == buckets and initialized(self.counts))
    @ensures(forall(Int, lambda i: implies(0 <= i and i < buckets, self.counts.unsafe_span()[i] == 0)))
    def __init__(out self, buckets: Int):
        self.counts = alloc(Layout[Int64](count=buckets))
        self.counts.unsafe_span().fill(0)
        self.n = buckets

    @requires(0 <= bucket and bucket < len(self.counts) and initialized(self.counts))
    @requires(self.counts.unsafe_span()[bucket] < 1000)
    @ensures(len(self.counts) == len(old(self).counts) and initialized(self.counts))
    @ensures(self.counts.unsafe_span()[bucket] == old(self).counts.unsafe_span()[bucket] + 1)
    @ensures(forall(Int, lambda i: implies(0 <= i and i < len(self.counts) and i != bucket,
                                           self.counts.unsafe_span()[i] == old(self).counts.unsafe_span()[i])))
    def bump(mut self, bucket: Int):
        self.counts.unsafe_span()[bucket] += 1

    @requires(0 <= bucket and bucket < len(self.counts) and initialized(self.counts))
    @ensures(result == self.counts.unsafe_span()[bucket])
    def get(self, bucket: Int) -> Int64:
        return self.counts.unsafe_span()[bucket]

    def __deinit__(deinit self):
        dealloc(self.counts^)


def main():
    var t = Tally(3)
    t.bump(2)
    var a = t.get(2)
    var b = t.get(0)
    prove(a == 1 and b == 0)
    print(a, b)

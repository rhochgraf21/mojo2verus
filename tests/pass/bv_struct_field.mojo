# `prove(..., by=bit_vector)` over struct fields: Verus's bit-vector mode cannot read a field, so the translator binds
# each field read to a local first.
struct Ring:
    var cap: Int

    def __init__(out self, cap: Int):
        self.cap = cap

    @requires(self.cap == 8)
    @ensures(result <= self.cap and result >= 0)
    def low(self, i: Int) -> Int:
        prove((self.cap & 7) == 0, by=bit_vector, requires=(self.cap == 8,))
        var r = i & self.cap
        prove((i & self.cap) <= self.cap and (i & self.cap) >= 0, by=bit_vector, requires=(self.cap >= 0,))
        return r

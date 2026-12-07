# verus-test: std.rs::hash_map_clone_issue1835
# verus-expect: fail 1
# `HashMap<u64, WeirdPair>` is `Dict[UInt64, WeirdPair]`; `h.clone()` is `h.copy()`; the custom
# `Clone` is a custom copy constructor with the same postcondition. `h@.dom()` equality is stated
# as key membership (`0 in h`), `h@[0]` is `h[0]`.
struct WeirdPair(Copyable, Equatable):
    var x: UInt64
    var y: UInt64

    def __init__(out self, x: UInt64, y: UInt64):
        self.x = x
        self.y = y

    @ensures(self.x == copy.x and self.y == 0)
    def __init__(out self, *, copy: Self):
        self.x = copy.x
        self.y = 0

    def __eq__(self, other: WeirdPair) -> Bool:
        return self.x == other.x and self.y == other.y


def test():
    var h = Dict[UInt64, WeirdPair]()
    h[0] = WeirdPair(1, 2)
    var h2 = h.copy()
    prove(forall(UInt64, lambda k: iff(k in h2, k in h)))
    prove(h2[0] == WeirdPair(1, 0) or h[0] == h2[0])


def test_fails():
    var h = Dict[UInt64, WeirdPair]()
    h[0] = WeirdPair(1, 2)
    var h2 = h.copy()
    prove(forall(UInt64, lambda k: iff(k in h2, k in h)))
    prove(h2[0] == WeirdPair(1, 2))  # FAILS

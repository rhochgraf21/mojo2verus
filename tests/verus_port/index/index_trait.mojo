# verus-test: index.rs::index_trait
# verus-expect: fail 1
# Rust `Index`/`IndexMut` impls are Mojo `__getitem__`/`__setitem__` methods; `index_req` is the
# `@requires` of `__getitem__`. `&mut [u8; 5]` is a `mut a: Array[UInt8, 5]`; `*a.index_mut(2) = 7` is
# `a.__getitem__(2) = 7` (Mojo Array `__getitem__` returns a mutable reference); `&mut a[1..3]` is the mutable Span `Span(a)[1:3]`.
@fieldwise_init
struct One[T: Copyable & Deinitable](Copyable):
    var v: Self.T

    @requires(index == 0)
    @ensures(result == self.v)
    def __getitem__(self, index: UInt) -> Self.T:
        return self.v.copy()

    @requires(index == 0)
    @ensures(self.v == value)
    def __setitem__(mut self, index: UInt, var value: Self.T):
        self.v = value^


@requires(x.v == 3)
def test_immut(x: One[UInt32]):
    var value = x[0]
    prove(value == 3)

    _ = x[1]  # FAILS


@requires(x.v == 3)
@ensures(x.v == 4)
def test_mut(mut x: One[UInt32]):
    x[0] += 1


def test_assign_via_index_mut_function(mut a: Array[UInt8, 5]):
    a.__getitem__(2) = 7
    prove(a[2] == 7)


def test_slice_index_mut(mut a: Array[UInt8, 5]):
    var r = Span(a)[1:3]
    r[1] = 7
    prove(r[1] == 7)
    prove(a[2] == 7)

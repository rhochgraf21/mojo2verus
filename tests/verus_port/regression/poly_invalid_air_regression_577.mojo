# verus-test: regression.rs::poly_invalid_air_regression_577
# verus-expect: ok
trait Foo:
    def do_something(mut self, val: UInt8):
        ...


struct Bar(Foo):
    var vec: List[UInt8]
    var field0: UInt8

    def __init__(out self):
        self.vec = List[UInt8](capacity=2)
        self.field0 = 0

    def do_something(mut self, val: UInt8):
        self.field0 = val

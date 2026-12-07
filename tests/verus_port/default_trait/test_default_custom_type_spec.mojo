# verus-test: default_trait.rs::test_default_custom_type_spec
# verus-expect: ok
# `impl Default for MyType` -> a `Defaultable` struct with a no-argument `__init__` (Mojo's default constructor).
struct MyType(Copyable, Defaultable):
    var x: UInt32
    var y: Bool

    @ensures(self.x == 10)
    @ensures(self.y == True)
    def __init__(out self):
        self.x = 10
        self.y = True


@ensures(result.x == 10)
@ensures(result.y == True)
def mk() -> MyType:
    return MyType()


def test():
    var v = mk()
    prove(v.x == 10)
    prove(v.y == True)

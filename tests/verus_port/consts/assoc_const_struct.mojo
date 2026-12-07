# verus-test: consts.rs::assoc_const_struct
# verus-expect: ok
@fieldwise_init
struct Foo(Copyable, Movable):
    comptime BAR = Foo()

    def get_bar(self) -> Foo:
        return materialize[Foo.BAR]()

# expect-error: required member 'SCALE' is not specified
# expect-stage: mojo
trait Scaled:
    comptime SCALE: Int

    def get(self) -> Int:
        ...


@fieldwise_init
struct S(Scaled, Copyable):
    var n: Int

    def get(self) -> Int:
        return self.n

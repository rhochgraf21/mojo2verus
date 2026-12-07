# expect-stage: mojo
trait Named:
    def name_len(self) -> Int:
        ...


@fieldwise_init
struct Thing(Named):
    var x: Int

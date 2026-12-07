# verus-test: when_used_as_spec.rs::vec_len_regression_issue212
# verus-expect: ok
# `Vec<()>` -> `List[Unit]` with an empty struct `Unit` for `()`; `Vec::new()` -> `[]`
# (`List[Unit]()` is rejected by mojo2verus, G19).
@fieldwise_init
struct Unit(Copyable):
    pass


@fieldwise_init
struct S(Movable):
    var vec: List[Unit]

    @spec
    def f(self) -> Bool:
        return 0 < len(self.vec)


def test():
    var v: List[Unit] = []
    var s = S(v^)
    prove(not s.f())
    s.vec.append(Unit())
    prove(s.f())

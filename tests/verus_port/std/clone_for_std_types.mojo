# verus-test: std.rs::clone_for_std_types
# verus-expect: fail 1
# Partial port. `v.clone()` is `v.copy()`, `char` is `Codepoint`, `w@ =~= v@` is `w == v` (deep list
# equality). A custom `Clone` impl is a custom `__copyinit__` (List.copy() copies each element with it).
# Omitted: `Vec<&Y>` (no references in Mojo lists); the deep_view tests (Mojo lists have only a deep
# view, so `c2@ == v2@` -- which FAILS in Verus because the inner Vecs are distinct objects -- has no
# Mojo counterpart; 2 of Verus's 3 failures); slice/array deep_view. The ported subset has 1 failure.
def test_bool(v: Bool):
    var w = v.copy()
    prove(w == v)


def test_bool_vec(v: List[Bool]):
    var w = v.copy()
    prove(w == v)


def test_char(v: Codepoint):
    var w = v.copy()
    prove(w == v)


def test_char_vec(v: List[Codepoint]):
    var w = v.copy()
    prove(w == v)


struct X(Copyable):
    var i: UInt64

    def __init__(out self, i: UInt64):
        self.i = i

    def __init__(out self, *, copy: Self):
        self.i = 0


@requires(len(v) >= 1)
def test_vec_fail(v: List[X]):
    var w = v.copy()
    prove(v[0].i == w[0].i)  # FAILS

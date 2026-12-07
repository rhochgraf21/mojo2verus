# verus-test: examples/std_test/option_test.rs
# verus-expect: ok
# `runtime_assert` is Mojo's `assert` (checked at run time and verified). Option<i32> is
# Optional[Int32]: is_some/is_none are `is not None`/`is None`, unwrap is `.value()`, unwrap_or is
# `or_else`, `if let Some(r) = a.as_ref()` is a None check plus `.value()`.
# Partial port: expect_test (Mojo's Optional has no `expect`) and ok_or_test (Result) are omitted.
def is_some_test():
    var a: Optional[Int32] = None
    var b: Optional[Int32] = Int32(2)
    assert not (a is not None)
    assert b is not None


def is_none_test():
    var a: Optional[Int32] = None
    var b: Optional[Int32] = Int32(2)
    assert a is None
    assert not (b is None)


def as_ref_test():
    var a: Optional[Int32] = Int32(2)
    if a is not None:
        assert a.value() == 2
    else:
        assert False


def unwrap_test():
    var a: Optional[Int32] = Int32(2)
    var b: Optional[Int32] = Int32(4)
    assert a.value() == 2
    assert a.value() != b.value()


def unwrap_or_test():
    var a: Optional[Int32] = Int32(2)
    var b: Optional[Int32] = None
    assert a.or_else(3) == 2
    assert b.or_else(3) == 3

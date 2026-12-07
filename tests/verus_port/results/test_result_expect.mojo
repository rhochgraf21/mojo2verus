# verus-test: results.rs::test_result_expect
# verus-expect: ok
# Mojo has no Result type; `Result<i8, Err>` has distinct payload types, so it maps to
# `Variant[Int8, Err]` (`is Ok` -> `isa[Int8]()`, `unwrap()` and `expect(msg)` -> `[Int8]`, `->Err_0` -> `[Err]`).
from std.utils import Variant


@fieldwise_init
struct Err(Copyable):
    var error_code: Int


@proof
def test_result():
    var ok_result = ghost(Variant[Int8, Err](Int8(1)))
    prove(ok_result.isa[Int8]())
    prove(ok_result[Int8] == 1)
    var err_result = ghost(Variant[Int8, Err](Err(-1)))
    prove(err_result.isa[Err]())
    prove(err_result[Err] == Err(-1))

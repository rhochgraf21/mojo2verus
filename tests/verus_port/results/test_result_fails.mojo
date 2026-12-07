# verus-test: results.rs::test_result_fails
# verus-expect: fail 2
# Mojo has no Result type; `Result<int, Err>` -> `Variant[Int, Err]` (`is Ok` -> `isa[Int]()`).
from std.utils import Variant


@fieldwise_init
struct Err(Copyable):
    var error_code: Int


@proof
def test_ok_result():
    var ok_result = ghost(Variant[Int, Err](1))
    prove(ok_result.isa[Err]())  # FAILS


@proof
def test_err_result():
    var err_result = ghost(Variant[Int, Err](Err(-1)))
    prove(err_result.isa[Int]())  # FAILS

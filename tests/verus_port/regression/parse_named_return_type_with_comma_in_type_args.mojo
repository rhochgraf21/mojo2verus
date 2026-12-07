# verus-test: regression.rs::parse_named_return_type_with_comma_in_type_args
# verus-expect: ok
# `Map<int, int>` is `Dict[Int, Int]` (a vstd Map in specs); `Map::empty()` is `Dict[Int, Int]()`.
@proof
@ensures(result == Dict[Int, Int]())
def some_proof() -> Dict[Int, Int]:
    return Dict[Int, Int]()


@proof
def cats():
    var m = some_proof()
    prove(m == Dict[Int, Int]())

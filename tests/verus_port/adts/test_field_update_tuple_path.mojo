# verus-test: adts.rs::test_field_update_tuple_path
# verus-expect: ok
@fieldwise_init
struct X(Copyable):
    var i: UInt8
    var j: UInt8


@fieldwise_init
struct Y(Copyable):
    var x: X


@ensures(result == 10)
def get_i() -> UInt8:
    return 10


def tup_test1():
    var y = (Y(x=X(i=12, j=25)), 13)
    y[0].x.i = 10

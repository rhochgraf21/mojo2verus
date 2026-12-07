# verus-test: std.rs::signed_wrapping_mul
# verus-expect: fail 1
@wrapping
def test():
    var i = Int64(1000) * 2000
    prove(i == 2000000)
    i = Int64(1000) * -2000
    prove(i == -2000000)
    i = Int64(12345678901) * 45678912301
    prove(i == -7911882469911038895)
    i = Int64(92345678901) * 175678912301
    prove(i == 8500384234389190737)
    i = Int64(12) * 2305843009213693952
    prove(i == -9223372036854775808)
    prove(False)  # FAILS

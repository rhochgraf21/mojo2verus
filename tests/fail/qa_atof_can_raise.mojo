# expect-stage: verus
# `Float64(s)` is opaque to proofs: even for a string literal such as "12", nothing says it does not raise, so a
# function promising never to raise cannot contain it.


@ensures_err(False)
def parse() raises -> Int:
    var x = Float64(String("12"))
    return 1

# check-flags: --wrapping
# Bool as an ordered integer: comparisons, ~, MAX/MIN, explicit dunders, augmented &=.
def main():
    var t = True
    var f = False
    print(f < t, t < f, t <= t, f >= t, t > f, ~t, ~f, Bool.MAX, Bool.MIN, t.__lt__(f), t.__rand__(f))
    var x = t
    x &= f
    print(x)

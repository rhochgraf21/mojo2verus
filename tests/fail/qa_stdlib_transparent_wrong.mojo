# expect-stage: verus
# expect-error: assertion failed
# expect-mojo: 8
# A wrong claim about a transparent stdlib result (clamp gives 5, not 4) must be refuted.
def main():
    var a = Int32(7)
    var c = a.clamp(Int32(0), Int32(5))
    prove(c == 4)
    print(c)

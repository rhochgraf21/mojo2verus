# A transparent single-return stdlib body (SIMD.clamp) is verified: its result is known to proofs.
def main():
    var a = Int32(7)
    var c = a.clamp(Int32(0), Int32(5))
    prove(c == 5)
    print(c)

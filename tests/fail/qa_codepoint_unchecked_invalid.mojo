# expect-stage: verus
# expect-error: assertion failed
# expect-mojo: 9
# check-flags: --wrapping
# `Codepoint(unsafe_unchecked_codepoint=u)` does not check u in Mojo; a surrogate would be an invalid Codepoint, so
# validity is a proof obligation here.
def main():
    var u = UInt32(0xD800)
    var c = Codepoint(unsafe_unchecked_codepoint=u)
    print(c.to_u32())

# expect-stage: verus
# `s[codepoint=a:b]` aborts in Mojo when b exceeds the codepoint count ("slice end index 13 is out of bounds,
# valid range is 0 to 12"): an obligation, which fails here.


def main():
    var t = "héllo, wörld"
    print(String(t[codepoint=0:13]))

# check-flags: --wrapping
# `for c in s` over a String (a slice per codepoint), len() of a tuple, printing a Codepoint (its character),
# String(codepoint).
def main():
    var s = String("aé€")
    for c in s:
        print(c, c.byte_length())
    var t = (1, 2, 3)
    print(len(t))
    for c in "xy".codepoints():
        print(c)
    var c = Codepoint(233)
    print(String(c), c)

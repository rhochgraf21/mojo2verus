# check-flags: --wrapping
# splitlines edge cases: \r\n, lone \r, tab (a line boundary in Mojo 1.2), \x0b-\x1e, U+0085, U+2028/2029, empty
# lines, a trailing newline, multibyte text.
def show(t: String):
    var ls = t.splitlines()
    var ks = t.splitlines(keepends=True)
    print(len(ls), len(ks))
    for l in ls:
        print("[" + l + "]", l.byte_length())
    for k in ks:
        print(k.byte_length())


def main():
    show(String("a\nb\r\nc\n\nd\re\x1cf"))
    show(String("tab\there"))
    show(String("\r\n\r\n"))
    show(String("\r\r\n\n"))
    show(String("x\x0by\x0cz\x1dw\x1eq"))
    show(String("p\u0085q r s"))
    show(String(""))
    show(String("end\n"))
    show(String("é\nü"))

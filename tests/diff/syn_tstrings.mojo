# t-strings: `t"a{e}b"` is `"a" + String(e) + "b"` (it prints, and converts with String(), to exactly that);
# `{{`/`}}` are literal braces; adjacent t-strings join.
def label(x: Int, s: String) -> String:
    return String(t"[{x}:{s}]")


def main():
    var x = 42
    var s = "hi"
    var b = True
    print(t"x={x}, s={s}, b={b}, e={x + 1}, {{braces}}")
    var st = label(x, s)
    print(st, st.byte_length())
    print(t"{Int8(-5)} {UInt8(200)}" t" and {s}!")

# Phase D: atol / Int(String) (exact accept/reject and value; Mojo's error message), removeprefix/removesuffix,
# `*`, ascii_ljust/rjust/center, is_ascii_digit.


def parse(s: String):
    try:
        print("[" + s + "]", atol(s))
    except e:
        print("[" + s + "] raises", e)


def main() raises:
    var cases: List[String] = ["", " ", "0", "-0", "+5", "  42  ", "\t7\n", "1_000", "_1", "1__0", "1_", "0x1f",
                               "007", "-", "+", "12a", "- 5", "\x1c5", "1 2", "+1_0", "-_1",
                               "9223372036854775807", "9223372036854775808", "-9223372036854775808",
                               "-9223372036854775809", "1_00000000000000000_000", "99999999999999999999x"]
    for c in cases:
        parse(c)
    print(Int(String(" -31 ")), atol("12", 10))
    var s = String("TestHook")
    print(s.removeprefix("Test"), s.removeprefix("Hook"), s.removesuffix("Hook"), s.removesuffix(""), s.removeprefix(""))
    print(String("ab") * 3, "|", String("ab") * 0, "|", String("ab") * -2, "|", String("") * 4, "|")
    print(String("ab").ascii_ljust(5, "*"), String("ab").ascii_rjust(5), String("ab").ascii_center(5, "-"))
    print(String("abcdef").ascii_center(3), String("abc").ascii_center(6, "-"), String("a").ascii_center(4, "-"))
    print(String("ab").ascii_ljust(-1), String("ab").ascii_rjust(width=4, fillchar="0"))
    print(String("").is_ascii_digit(), String("12").is_ascii_digit(), String("1a").is_ascii_digit())
    print(String("a") < String("b"), String("ab") >= String("a"), String("B") > String("a"))

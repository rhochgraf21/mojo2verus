@ensures(result == "hi " + s)
def greet(s: String) -> String:
    return "hi " + s


@ensures(result == (s.byte_length() > 0 and s.as_bytes()[0] == 104))
def starts_h(s: String) -> Bool:
    if s.byte_length() == 0:
        return False
    return s.as_bytes()[0] == 104


@ensures(result >= 0 and result <= s.byte_length())
def count_l(s: String) -> Int:
    var n = s.byte_length()
    var c = 0
    for b in s.as_bytes():
        invariant(c >= 0 and c <= loop_index() and loop_index() <= n)
        if b == 108:
            c += 1
    return c


@fieldwise_init
struct Person(Copyable):
    var name: String
    var age: Int


def main():
    var s: String = "héllo"
    var t = s
    t += "!"
    print(s, t, s.byte_length(), len(s.as_bytes()), s.count_codepoints())
    prove(s == "héllo")
    prove(t == "héllo!")
    print(s == "héllo", s != t, String("abc") < "abd", String("ab") < "abc", String("b") < "abc")
    print(s.find("l"), s.find("zz"), s.find(""), s.find("", 3), s.find("l", 5), s.find("l", -2))
    print(s.startswith("hé"), s.endswith("lo"), "ll" in s, "x" not in s)
    print(String("b") <= "b", String("c") > "b", String("a") >= "b", String("ab") <= "a", s.find(t))
    var u = String(s[byte=0:1])
    print(u, String(42), String(-7), greet(u), starts_h(s), count_l(s))
    var p = Person("bob", 3)
    var q = p.copy()
    q.name += "x"
    print(p.name, q.name)
    var xs: List[String] = ["a", "b"]
    xs.append("c")
    var first = xs[0]
    print(xs[2], len(xs), first)
    var e = String()
    print(Bool(e), Bool(s), e.byte_length(), String(True))


@ensures(result == (needle in hay))
def has(hay: String, needle: String) -> Bool:
    return hay.find(needle) != -1

@fieldwise_init
struct P(Copyable):
    var name: String
    var age: Int

def greet(s: String) -> String:
    return "hi " + s

def main():
    var s: String = "héllo"
    var t = s
    t += "!"
    print(s, t, s.byte_length(), len(s.as_bytes()), s.count_codepoints())
    print(s == "héllo", s != t, "abc" < "abd", "ab" < "abc", "b" < "abc")
    print(s.as_bytes()[1], s.as_bytes()[5])
    print(s.find("l"), s.find("zz"), s.find(""), s.find("", 3), s.find("l", 5), s.find("l", -2))
    print(s.startswith("hé"), s.endswith("lo"), "ll" in s, s.count("l"))
    var u = String(s[byte=0:1])
    print(u, String(42), String(-7), greet(u))
    var p = P("bob", 3)
    var q = p.copy()
    q.name += "x"
    print(p.name, q.name)
    var xs: List[String] = ["a", "b"]
    xs.append("c")
    print(xs[2], len(xs))
    var e = String()
    print(Bool(e), Bool(s), e.byte_length())
    var bb = s.as_bytes()
    print(bb[0])
    # print(s[byte=2:3])  -> aborts: "String span starts on2 which is not a codepoint boundary."

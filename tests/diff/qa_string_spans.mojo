# Spans of Strings (a slice of a List[String] is a view: writes reach the List; reads are copies) and
# codepoint slices `s[codepoint=a:b]` (Mojo aborts unless 0 <= a <= b <= the codepoint count).

def show(s: Span[String, _]):
    for x in s:
        print(x, end=" ")
    print(len(s))


def main():
    var data: List[String] = ["a", "b", "c", "d", "e"]
    var s = data[1:3]
    s[0] = "X"
    print(data[1], s[0], s[1], len(s))
    show(data[2:5])
    show(s)
    var text = "Hello, World!"
    var hi = text[codepoint=0:5]
    print(String(hi))
    var t = "héllo, wörld"
    print(String(t[codepoint=1:3]), String(t[codepoint=8:]), String(t[codepoint=:2]), String(t[codepoint=12:12]))

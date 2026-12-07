# check-flags: --wrapping
# Optional: `opt[]` raises EmptyOptionalError[T]() when empty (the message as Mojo prints it), unsafe_value(), Bool.
def main() raises:
    var n: Optional[Int] = None
    try:
        print(n[])
    except e:
        print("caught", e)
    var s: Optional[String] = None
    try:
        print(s[])
    except e:
        print("caught", e)
    var b: Optional[Bool] = None
    try:
        print(b[])
    except e:
        print("caught", e)

    more()

def more() raises:
    var x = Optional(3)
    var n: Optional[Int] = None
    print(x[], x.unsafe_value(), x.value(), Bool(x), Bool(n), not n, x.or_else(0), n.or_else(7))
    if x:
        print("some")

# verus-test: std.rs::print_ok
# verus-expect: ok
# `println!` is Mojo's `print` (format specifiers have no Mojo counterpart; `{:04}` is printed plainly).
def test():
    print("ok")
    print("ok", 2, "!")
    print("ok", 2 + 2, "!")
    print("ok", 2 + 2, "!")
    print("ok", 2 + 2, "!")
    var u: UInt = 5 + 5
    var x = "hello"
    print("ok", 2 + 2, "then", True, "then", x, "and", u)

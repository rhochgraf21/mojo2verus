# check-flags: --wrapping
# Printing tuples and String(tuple) ("(a, b)", "(a,)"; Strings unquoted), divmod (its stdlib body, verified),
# String.join of a list literal.
def main():
    print(divmod(7, 2), divmod(-7, 2))
    var t = (1, String("a"), True)
    print(t)
    print(String(t))
    var u = (Int8(3),)
    print(u)
    print(String(", ").join([String("a"), String("b")]))

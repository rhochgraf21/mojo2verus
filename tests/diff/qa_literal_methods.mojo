# check-flags: --wrapping
# StringLiteral receivers use the String models (upper, split, find, strip, ordering, *, in, count, ...);
# IntLiteral explicit dunders.
def main():
    print("abc".upper(), "a,b".split(","), "abc".find("c"), "  x ".strip(), "abc".startswith("a"), "ab" + "cd", "abc".byte_length(), "abc" < "abd", "x" * 3, "a" in "cat", "abc".count("b"), "Ab".lower(), "abc".endswith("c"), "abc".rfind("c"), "1,2".split(",")[1], "abc" == "abc")
    print((5).__add__(3), (7) // 2, abs(-3))

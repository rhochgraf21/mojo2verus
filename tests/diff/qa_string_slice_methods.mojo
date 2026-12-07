# check-flags: --wrapping
# StringSlice values (a copy of the bytes) use the String models; StringSlice's own stdlib methods are the
# fallback for strings, before String's (which mostly delegate to them).
def main():
    var s = String("Hello World")
    var x = StringSlice(s)
    print(x.upper(), x.lower(), x.startswith("He"), x.endswith("ld"), x.find("o"), x.strip(), x.count("o"))
    print("abc".upper(), "abc".find("b"), "a,b".split(","))
    print(x.byte_length(), x.is_ascii_digit(), x.replace("o", "0"))

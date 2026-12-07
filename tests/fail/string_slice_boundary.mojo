# expect-error: precondition not satisfied
# Mojo aborts when a byte slice does not start on a codepoint boundary ("é" is two bytes).
def main():
    var s: String = "héllo"
    var u = String(s[byte=2:3])
    print(u)

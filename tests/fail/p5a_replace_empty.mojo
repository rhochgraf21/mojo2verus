# expect-error: precondition not satisfied
# Mojo's replace with an empty pattern inserts before each character (observed); it is not modeled.
def main():
    var s = String("abc")
    print(s.replace("", "-"))

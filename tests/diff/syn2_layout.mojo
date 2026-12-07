# check-flags: --wrapping
# Layouts Mojo accepts that the Python grammar does not: `-> T` on the line after the signature, and an empty body
# (only a comment) at the end of the file.
def f() raises
    -> Int:
    return 7


def main() raises:
    var a = 1
    var same = a == 1
    print(same, f())
    print("end")


def nothing():
    # only a comment

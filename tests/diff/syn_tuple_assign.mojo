# Tuple assignment, parenthesized or not, also of fields inside __init__; a swap evaluates the right side first.
struct RGB(Copyable):
    var r: UInt8
    var g: UInt8
    var b: UInt8

    def __init__(out self, r: UInt8, g: UInt8, b: UInt8):
        (self.r, self.g, self.b) = (r, g, b)


def main():
    var c = RGB(1, 2, 3)
    print(c.r, c.g, c.b)
    var a = 1
    var b = 2
    (a, b) = (b, a)
    print(a, b)
    a, b = b, a
    print(a, b)

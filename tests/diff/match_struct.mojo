@fieldwise_init
struct Pair(Copyable):
    var a: Int
    var b: Bool


def main():
    var p = Pair(3, True)
    match p:
        case Pair(a=var x, b=y):
            x += 1
            print(x, y)
    print(p.a)
    match Pair(7, False):
        case Pair(b=z):
            print(z)

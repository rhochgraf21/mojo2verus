@fieldwise_init
struct P(Copyable, Equatable):
    var x: Int

    def __eq__(self, other: Self) -> Bool:
        return self.x % 10 == other.x % 10


def main():
    var a = P(13)
    var b = P(23)
    var c = P(4)
    print(a != b, a != c, a == b)

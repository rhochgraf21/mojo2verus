# Writing values (print / String(...)): a struct's own `write_to(self, mut writer: Some[Writer])`, the default
# Writable (`Name[params](field=value, ...)`), nested values, and `String(a, b, ...)` (the arguments concatenated).


@fieldwise_init
struct Fudge[sugar: Int, cream: Int, chocolate: Int = 7](Writable):
    pass


@fieldwise_init
struct G[b: Bool, u: UInt8](Writable):
    var v: Int


@fieldwise_init
struct H(Writable):
    var xs: List[Int]
    var f: Float64
    var o: Optional[Int]
    var g: G[False, 9]


@fieldwise_init
struct Point(ImplicitlyCopyable, Writable):
    var x: Int
    var y: Int

    def write_to(self, mut writer: Some[Writer]):
        writer.write("(", self.x, ", ", self.y, ")")


@fieldwise_init
struct Segment(Writable):
    var a: Point
    var b: Point

    def write_to(self, mut writer: Some[Writer]):
        self.a.write_to(writer)
        writer.write(" -> ")
        self.b.write_to(writer)


def main():
    print(Fudge[5, 5, 7]())
    print(G[True, 3](4))
    print(H([1, 2], 1.5, None, G[False, 9](-1)), H([], -0.25, 3, G[False, 9](0)))
    print(String("a", 1, True, 2.5, " ", Fudge[1, 2]()))
    var p = Point(1, -2)
    print(p, Segment(p, Point(3, 4)))
    var s = String(Segment(Point(0, 0), p))
    print(s, s.byte_length())

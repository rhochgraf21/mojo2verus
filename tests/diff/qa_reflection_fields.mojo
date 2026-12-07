# Field reflection (`reflect[T]`, a builtin): `field_count()`, `field_names()`, `field_types()[k]` (a type,
# usable in annotations and `conforms_to`), `field["name"].T`, `field_ref[k](x)` (the place `x.<field k>`, read
# or assigned), `field_offset[index=k]()` (C layout), inside `comptime for` loops that unroll per field, and a
# local trait alias (`comptime Usable = Copyable & Deinitable`). Everything is resolved at translation time.


@fieldwise_init
struct Config(Copyable, Movable):
    var host: String
    var port: Int
    var verbose: Bool


@fieldwise_init
struct Opaque(Movable):
    var tag: Int


struct Packet:
    var flags: UInt8
    var id: UInt32
    var payload: UInt64

    def __init__(out self):
        self.flags = 0
        self.id = 0
        self.payload = 0


trait MakeCopyable:
    def copy_to(self, mut other: Self):
        comptime field_count = reflect[Self].field_count()
        comptime field_types = reflect[Self].field_types()
        comptime Usable = Copyable & Deinitable
        comptime for idx in range(field_count):
            comptime field_type = field_types[idx]
            comptime if conforms_to(field_type, Usable):
                reflect[Self].field_ref[idx](other) = reflect[Self].field_ref[idx](self).copy()


@fieldwise_init
struct Multi(MakeCopyable):
    var w: String
    var x: Int


@fieldwise_init
struct PartlyCopyable(MakeCopyable):
    var n: Int
    var blob: Opaque


def diff_fields[T: AnyType](a: T, b: T) -> List[String]:
    comptime names = reflect[T].field_names()
    comptime types = reflect[T].field_types()
    var diffs = List[String]()
    comptime for idx in range(reflect[T].field_count()):
        comptime if conforms_to(types[idx], Equatable):
            ref a_val = reflect[T].field_ref[idx](a)
            ref b_val = reflect[T].field_ref[idx](b)
            if a_val != b_val:
                diffs.append(String(comptime (names[idx])))
    return diffs^


def main():
    print(reflect[Config].field_count(), reflect[Packet].field_count())
    var names = materialize[reflect[Config].field_names()]()
    print(names[0], names[2], len(names))
    comptime types = reflect[Config].field_types()
    comptime PortType = types[1]
    var port: PortType = 8080
    print(port)
    comptime h = reflect[Config].field["host"]
    var dh: h.T = "localhost"
    print(dh)
    var a = Multi("hi", 1)
    var b = Multi("", 0)
    a.copy_to(b)
    print(b.w, b.x)
    var p = PartlyCopyable(5, Opaque(100))
    var q = PartlyCopyable(0, Opaque(999))
    p.copy_to(q)
    print(q.n, q.blob.tag)
    var c1 = Config("localhost", 8080, False)
    var c2 = Config("localhost", 9090, True)
    print(diff_fields(c1, c2), len(diff_fields(c1, c1)))
    print(reflect[Packet].field_offset[index=0](), reflect[Packet].field_offset[index=1](),
          reflect[Packet].field_offset[index=2]())

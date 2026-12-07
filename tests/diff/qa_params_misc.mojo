# check-flags: --wrapping
# Compile-time parameter forms from the manual's examples:
# - String parameters, with defaults, positional and keyword (`speak[msg="baaa"]()`), in types (`Tag["a"]`)
# - struct parameters with defaults (`KwParamStruct[]()`, `KwParamStruct[name="World"]()`)
# - struct parameters inferred from the initializer's arguments (`One(123)`), from a @fieldwise_init struct's
#   fields, through another generic struct (`Two(One("a"), One("b"))`), and for a static method (`Two.fire`)
# - a legacy explicit self type whose parameters come from the receiver
# - an InlineLevel parameter (an optimization hint, with no effect on meaning)


def speak[a: Int = 3, msg: String = "woof"]():
    print(msg, a)


struct KwParamStruct[greeting: String = "Hello", name: String = "mojo"]:
    def __init__(out self):
        print(Self.greeting, Self.name)


@fieldwise_init
struct Tag[label: String]:
    var n: Int

    def show(self):
        print(Self.label, self.n)


def show_tag(t: Tag["fixed"]):
    t.show()


struct One[Type: Writable & Copyable & Deinitable]:
    var value: Self.Type

    def __init__(out self, value: Self.Type):
        self.value = value.copy()


struct Two[Type: Writable & Copyable & Deinitable]:
    var val1: Self.Type
    var val2: Self.Type

    def __init__(out self, one: One[Self.Type], another: One[Self.Type]):
        self.val1 = one.value.copy()
        self.val2 = another.value.copy()
        print(String(self.val1), String(self.val2))

    @staticmethod
    def fire(thing1: One[Self.Type], thing2: One[Self.Type]):
        print("fire", String(thing1.value), String(thing2.value))


@fieldwise_init
struct Container[ElementType: Movable & Deinitable]:
    var element: Self.ElementType

    @__allow_legacy_custom_self_type
    def __str__[StrElementType: Writable & Copyable & Deinitable, //](self: Container[StrElementType]) -> String:
        return String(self.element)


@inline(level)
def scaled[level: InlineLevel = .automatic](x: Int) -> Int:
    return x * 3


def interleave(v1: SIMD, v2: type_of(v1)) -> SIMD[v1.dtype, v1.length * 2]:
    var result = SIMD[v1.dtype, v1.length * 2]()
    comptime for i in range(v1.length):
        result[i * 2] = v1[i]
        result[i * 2 + 1] = v2[i]
    return result


def dependent[dtype: DType, //, value: Scalar[dtype]]():
    print(value, value * value, dtype.is_floating_point(), dtype.is_integral())


def mutate_span(span: Span[mut=True, Byte, _]) raises:
    for i in range(0, len(span), 2):
        if i + 1 < len(span):
            span.swap_elements(i, i + 1)


def lane_sum[dtype: DType, width: SIMDLength, //, values: SIMD[dtype, width], /, *, twice: Bool = False]() -> Int:
    var copy = SIMD[dtype, width](values)
    var t = 0
    for i in range(width):
        invariant(t >= -40000 * i and t <= 40000 * i)
        t += Int(copy[i])
    return t * 2 if twice else t


def main() raises:
    comptime vec = SIMD[DType.int16, 4](9, -3, 3, 1)
    print(lane_sum[vec](), lane_sum[vec, twice=True](), lane_sum[SIMD[DType.uint8, 2](200, 100)]())
    dependent[Int32(100000)]()
    dependent[UInt8(200)]()
    dependent[Float64(2.5)]()
    var bs = String("Robinson Crusoe")
    mutate_span(bs.unsafe_as_bytes_mut())
    print(bs)
    print(interleave(SIMD[DType.int16, 4](1, 2, 3, 4), SIMD[DType.int16, 4](5, 6, 7, 8)))
    speak()
    speak[5]()
    speak[7, "meow"]()
    speak[msg="baaa"]()
    var a = KwParamStruct[]()
    var b = KwParamStruct[name="World"]()
    var c = KwParamStruct[greeting="Hola"]()
    _ = a^
    _ = b^
    _ = c^
    show_tag(Tag["fixed"](4))
    var o = One(123)
    print(o.value)
    var s = One("Hello")
    print(s.value)
    var t = Two(One("infer"), One("me"))
    _ = t^
    Two.fire(One(1), One(2))
    print(Container(42).__str__(), Container("box").__str__())
    print(scaled(2), scaled[.never](2), scaled[.always](2))

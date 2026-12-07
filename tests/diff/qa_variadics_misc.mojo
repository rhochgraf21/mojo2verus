# check-flags: --wrapping
# Variadic forms from the manual's examples:
# - `mut *strs: String`: the caller's variables are updated (copied in, updated, written back after the call)
# - `var **kwargs: Int`: a StringDict of the remaining keyword arguments, in the order given
# - `[*Ts: Intable](*args: *Ts)`: a heterogeneous pack, one instance per list of argument types
# - `VariadicList[Int, _]`, a String literal default, `reflect[T].name()`

from std.collections import StringDict


def make_worldly(mut *strs: String):
    for ref s in strs:
        s += " world"


def bump(mut *xs: Int):
    for ref x in xs:
        x += 1


def print_nicely(var **kwargs: Int):
    for item in kwargs.items():
        print(item.key, "=", item.value)


def int_kwargs(var **kwargs: Int) -> StringDict[Int]:
    return kwargs^


def count_many_things[*ArgTypes: Intable](*args: *ArgTypes) -> Int:
    var total = 0
    comptime for i in range(args.__len__()):
        total += Int(args[i])
    return total


def print_all[*Ts: Writable](*args: *Ts):
    comptime for idx in range(args.__len__()):
        print(args[idx], end=" ")
    print()


def list_len(values: VariadicList[Int, _]) -> Int:
    return len(values)


def variadic_list_len(*values: Int) -> Int:
    return list_len(values)


def connect(host: String = "www.modular.com", port: Int = 80):
    print(host, port)


@fieldwise_init
struct Pt(Copyable, Writable):
    var x: Int


def name_of[T: AnyType]() -> String:
    return reflect[T].name()


def main():
    var a = String("hello")
    var b = String("hi")
    make_worldly(a, b)
    print(a, b)
    var x = 1
    var y = 2
    bump(x, y)
    print(x, y)
    print_nicely()
    print_nicely(a=7, y=8)
    var k = int_kwargs(p=1, q=2)
    print(len(k), "p" in k, "z" in k)
    print(count_many_things(5, 11.7, 12), count_many_things())
    print_all("Hello", 42, True)
    print(variadic_list_len(1, 2, 3), variadic_list_len())
    connect()
    connect(port=8080)
    print(name_of[Int](), name_of[String](), name_of[Pt](), name_of[List[UInt8]](), name_of[SIMD[DType.int32, 4]]())

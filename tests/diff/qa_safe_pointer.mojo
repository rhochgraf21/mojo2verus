# A safe `Pointer(to=place)` held in a local is an alias of the place: `p[]` reads and writes it, copies point to
# the same place, and assignments to the variable are seen through the pointer.
from std.memory import Pointer


def main():
    var some_value: Int = 42
    var ptr = Pointer(to=some_value)
    print(ptr[])
    var copied_ptr = ptr
    copied_ptr[] = 7
    print(some_value, ptr[])
    some_value += 1
    print(copied_ptr[])
    ptr[] += 10
    print(some_value)
    var names: List[String] = ["a", "b"]
    var p0 = Pointer(to=names[1])
    p0[] += "!"
    print(names[1], p0[])

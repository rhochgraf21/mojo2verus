# check-flags: --wrapping
# A method returning `Pointer(to=self.o_ptr[])` (manual/values/lifetimes, derived origins): the Pointer names the
# String the OwnedPointer owns.
from std.memory import OwnedPointer, Pointer

struct BoxedString:
    var o_ptr: OwnedPointer[String]

    def __init__(out self, value: String):
        self.o_ptr = OwnedPointer(value)

    def as_ptr(mut self) -> Pointer[String, origin_of(self.o_ptr[])]:
        return Pointer(to=self.o_ptr[])


def main():
    var b = BoxedString("hello")
    var p = b.as_ptr()
    print(p[])
    p[] += " world"
    print(p[], p[].byte_length())
    print(b.o_ptr[])

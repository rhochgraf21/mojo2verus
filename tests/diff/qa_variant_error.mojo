# A Variant as the raised type (`raises FileError`, with FileError a Variant of two Writable structs): the
# handler gets the Variant (`isa`, `e[T]`). Propagated into an untyped `raises`, it becomes an Error whose message
# is the active member's `write_to` text.

from std.utils import Variant


@fieldwise_init
struct Missing(Copyable, Writable):
    var path: String

    def write_to(self, mut writer: Some[Writer]):
        writer.write("missing: ", self.path)


@fieldwise_init
struct Denied(Copyable, Writable):
    var path: String
    var role: String

    def write_to(self, mut writer: Some[Writer]):
        writer.write("denied on ", self.path, " (needs ", self.role, ")")


comptime FileError = Variant[Missing, Denied]


def open_file(path: String) raises FileError -> String:
    if not path:
        raise FileError(Missing("?"))
    if path == "/secret":
        raise FileError(Denied("/secret", "admin"))
    return "contents of " + path


def untyped(path: String) raises -> String:
    return open_file(path)


def main():
    for p in ["/data", "", "/secret"]:
        try:
            print(open_file(p))
        except e:
            if e.isa[Missing]():
                print("not found:", e[Missing])
            elif e.isa[Denied]():
                print("no access:", e[Denied])
    for p in ["", "/secret", "/ok"]:
        try:
            print(untyped(p))
        except e:
            print("error:", e)

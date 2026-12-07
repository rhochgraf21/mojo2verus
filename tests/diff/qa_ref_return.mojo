# `-> ref[origin] T` results: a key function computes the index of the place every `return` names; a call is that
# place (read, bound with `ref`, or written through the binding), and the index is bounds-checked at the use site.


struct NameList:
    var names: List[String]

    def __init__(out self, *names: String):
        self.names = List[String]()
        for name in names:
            self.names.append(name)

    def __getitem__(ref self, index: Int) raises -> ref[self.names[0]] String:
        if index >= 0 and index < len(self.names):
            return self.names[index]
        else:
            raise Error("index out of bounds")


@requires(len(xs) > 0)
def first(ref xs: List[Int]) -> ref[xs[0]] Int:
    return xs[0]


def main() raises:
    var list = NameList("Thor", "Athena", "Dana", "Vrinda")
    ref name = list[2]
    print(name)
    name += "?"
    print(list[2])
    try:
        print(list[7])
    except e:
        print("caught:", e)
    var xs: List[Int] = [5, 6]
    ref f = first(xs)
    f = 50
    print(xs[0])
    print(first(xs) + 1)

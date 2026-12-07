# Initializer lists: `{a, k = b}` calls the initializer of the type the context expects (a variable annotation, a
# parameter type, a return type, also in the automatic spec twin); `{}` of a List or Dict is the empty collection.
@fieldwise_init
struct MyPair(Copyable):
    var first: Int
    var second: Int


@wrapping
def total(p: MyPair) -> Int:
    return p.first + p.second


def make() -> MyPair:
    return {7, 8}


def main():
    var p: MyPair = {first = 3, second = 4}
    print(p.first, p.second, total({10, 20}), total({1, second = 2}), make().second)
    var xs: List[Int] = {}
    var d: Dict[String, Int] = {}
    print(len(xs), len(d))

# check-flags: --wrapping
# A `ref` binding's borrow ends at its last use (manual/metaprogramming/reflection, types and origins): after it,
# the list it pointed into may be mutated.
@requires(len(list) > 0)
def first_ref[T: Movable](ref list: List[T]) -> ref[list[0]] T:
    return list[0]


def main():
    var l: List[Int] = [1, 2, 3]
    ref x = first_ref(l)
    print(x)
    x += 10
    print(l)
    l = [7, 8]
    print(first_ref(l))
    var m: List[Int] = [4, 5]
    for i in range(2):
        invariant(len(m) >= 2)
        ref y = m[0]
        print(y + i)
        m.append(i)
    print(m)

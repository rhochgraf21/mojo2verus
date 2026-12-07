# `x in xs` / `x not in xs` on Lists and Arrays (integers, Bool, String): a verified linear search with the exact
# specification (`xs.contains(x)`).


@ensures(result == (x in xs))
def has(xs: List[Int], x: Int) -> Bool:
    return x in xs


def main():
    var colors: List[String] = ["red", "green", "blue"]
    print("red" in colors, "yellow" not in colors, String("blue") in colors)
    var xs: List[Int] = [1, 2, 3]
    print(2 in xs, 5 in xs, has(xs, 3), has([], 1))
    var a = Array[Int8, 3](fill=4)
    print(Int8(4) in a, Int8(5) in a)

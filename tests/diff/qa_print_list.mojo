# print() of a List: `[a, b]`, each element written as print() writes it (strings unquoted), nested Lists too.


def main():
    var a: List[Int] = [1, 2, 3]
    var b: List[String] = ["a", "b'c", 'd"e']
    var c: List[Bool] = [True, False]
    var d: List[UInt8] = []
    var e: List[List[Int]] = [[1], [2, 3]]
    print(a, b, c, d, e)
    print(a, end="|")
    print(e, sep="-")

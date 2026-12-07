# check-flags: --wrapping
# reversed(range(n)), reversed(range(a, b)) (empty when a >= b), reversed(xs) over a List (empty too).
def main():
    for i in reversed(range(3)):
        print(i)
    for i in reversed(range(2, 5)):
        print(i)
    for i in reversed(range(5, 2)):
        print("never", i)
    var xs: List[Int] = [1, 2, 3]
    var t = 0
    for x in reversed(xs):
        print(x)
        t = t + x
    print(t)
    var e: List[Int] = []
    for x in reversed(e):
        print("never", x)

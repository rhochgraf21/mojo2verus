@requires(0 <= n and n <= 1000)
@ensures(result >= 0)
@ensures(result == (n + 1) // 2)  # strengthened after tests/qa/mutate.py
def evens(n: Int) -> Int:
    var c = 0
    for i in range(0, n, 2):
        invariant(c >= 0 and c <= i and c == i // 2 and i % 2 == 0 and i <= n + 1)
        c += 1
    return c


def main():
    print(evens(10))
    for i in range(10, 0, -3):
        print(i)

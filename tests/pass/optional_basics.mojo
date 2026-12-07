@ensures(implies(n >= 0, result is not None and result.value() == n))
@ensures(implies(n < 0, result is None))
def nonneg(n: Int) -> Optional[Int]:
    if n >= 0:
        return n
    return None


@requires(-100 < n and n < 100)
@ensures(result == (n + 1 if n >= 0 else -1))  # strengthened after tests/qa/mutate.py
def use(n: Int) -> Int:
    var o = nonneg(n)
    if o:
        return o.value() + 1
    return o.or_else(-1)


def main():
    var a: Optional[Int] = 5
    var b: Optional[Int] = None
    print(a.value(), a.or_else(1), b.or_else(9), Bool(a), Bool(b), a is None, b is None)
    print(use(3), use(-3))

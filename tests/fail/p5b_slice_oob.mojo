# expect-error: precondition not satisfied
# Mojo aborts on a slice end past the list ("slice end index 10 is out of bounds"): an obligation.
def main():
    var xs: List[Int] = [1, 2, 3, 4, 5]
    var s = xs[2:10]
    print(len(s))

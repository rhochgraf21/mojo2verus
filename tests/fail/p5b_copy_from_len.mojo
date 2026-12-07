# expect-error: precondition not satisfied
# copy_from: the model requires the lengths to match.
def main():
    var xs: List[Int] = [1, 2, 3, 4, 5]
    var ys: List[Int] = [7, 8, 9]
    var d = xs[0:2]
    d.copy_from(ys)
    print(xs[0])

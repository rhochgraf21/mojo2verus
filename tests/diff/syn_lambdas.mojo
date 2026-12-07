# check-flags: --wrapping
# Typed lambdas without arguments (`lambda -> Int: 42`, `lambda {mut list}: ...`), with an empty capture list, with
# implicit read captures, and with a `mut` capture that changes a List outside.
def main():
    var a = lambda (x: Int) {} -> Int: x + 1
    var y = 1
    var c = lambda (x: Int) -> Int: x * 2 + y
    var no_args = lambda -> Int: 42
    var list: List[Int] = [1]
    var d = lambda (x: Int) {mut list}: list.append(x)
    var e = lambda {mut list}: list.append(0)
    d(5)
    e()
    print(a(4), c(3), no_args(), len(list))

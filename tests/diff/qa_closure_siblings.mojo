# check-flags: --wrapping
# Nested functions and closures used inside other closures:
# - `origin_of(items).mut` of a `ref` argument depends on the caller's argument (a `mut` argument or a `var`
#   local is mutable; an `imm` argument is not): each query is a hidden Bool parameter bound at the call
# - a sibling nested def without captures, called from another nested def
# - `{var add}`: a closure capturing a closure; `add`'s own captures are passed along (it never assigns them)
# - `add(add(x))` with a by-value capture: the inner call runs first, into a temporary


def main():
    def check_mutability(ref items: List[Int]) -> String:
        def report() {ref items} -> String:
            comptime if origin_of(items).mut:
                return "mut"
            else:
                return "immut"

        return report()

    def from_read(imm xs: List[Int]) -> String:
        return check_mutability(xs)

    def from_mut(mut xs: List[Int]) -> String:
        return check_mutability(xs)

    var nums: List[Int] = [10, 20, 30]
    print(from_read(nums), from_mut(nums), check_mutability(nums))

    var n = 3

    def add(x: Int) {var n} -> Int:
        return x + n

    print(add(add(5)))

    def twice(x: Int) {var add} -> Int:
        return add(add(x))

    n = 100  # the closures keep their snapshot
    print(twice(5), twice(0), add(1))

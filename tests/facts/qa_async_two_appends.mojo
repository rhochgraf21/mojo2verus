# Observed on Mojo 1.2.0 (found by tests/qa/fuzz.py): an async function whose body is big enough cannot be awaited
# from another async function. Two appends to a `mut` List are enough (below); so is an Int8 body with a few
# checked `//` and `%` (`ap2`, from fuzz seed 700222). `mojo run` fails with "cannot guarantee tail call due to mismatched
# return types / failed to lower module to LLVM IR" (in one variant, the program crashed at run time with "pure
# virtual method called"). With one append, or when `main` runs the same function directly with `_run`, it works.
# No binary is produced, so verified claims are not affected; the fuzzer avoids the shape.
from std.runtime._asyncrt import _run


__async def ap(mut xs: List[Int], v: Int) -> Int:
    xs.append(v)
    xs.append(v)
    return len(xs)


__async def a(mut xs: List[Int], k: Int) -> Int:
    var c = ap(xs, k)
    var z = __await c^
    return z + len(xs)


__async def ap2(x: Int8, y: Int8) -> Int8:
    var w: Int8 = (((-x) % ((x & Int8(-3)) | Int8(1))) // (((-(Int8(127) << (y & Int8(7)))) & Int8(-3)) | Int8(1)))
    return ((x - y) - (x % ((y & Int8(-3)) | Int8(1)))) + w


__async def a2(x: Int8) -> Int8:
    return __await ap2(x, x)


def main():
    var xs: List[Int] = [1]
    print(_run(ap(xs, 2)))  # direct: works
    print(_run(ap2(Int8(5), Int8(-128))))  # direct: works
    print(_run(a(xs, 2)))  # nested: the module does not lower
    print(_run(a2(Int8(5))))  # nested: the module does not lower

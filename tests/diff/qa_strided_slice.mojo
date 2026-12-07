# Strided List slices `xs[a:b:c]` make a new List (List.__getitem__(StridedSlice)), with Slice.indices's
# normalization: negative bounds count from the end, out-of-range bounds clamp, a missing bound depends on the step.


def main():
    var items: List[Int] = [0, 1, 2, 3, 4, 5]
    print(items[::2], items[::-1], items[1:5:2], items[5:1:-2], items[:-1:3], items[10::-1])
    print(items[-2::1], items[-100:100:4], items[2:2:1], items[::-7], items[0:6:9223372036854775807])
    var a = items[::2]
    a[0] = 77
    print(a, items)
    var e: List[Int] = []
    print(e[::3], len(e[::-1]))

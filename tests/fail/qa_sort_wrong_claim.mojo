# expect-stage: verus
# expect-error: assertion failed
# expect-mojo: 8
# After sort the order is known, not the values' positions beyond it: zs[0] == 5 is not provable (it is -1).
def main():
    var zs: List[Int] = [5, -1, 5, 0]
    sort(zs)
    prove(len(zs) == 4 and zs[0] == 5)
    print(zs)

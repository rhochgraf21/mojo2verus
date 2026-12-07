# Differential test for P2: Mojo's `//`, `%` (floor) and `/` (truncating) over all sign combinations.
def main():
    for a in range(-9, 10):
        for b in range(-4, 5):
            if b != 0:
                print(a, b, a // b, a % b, a / b)
    var big = Int.MAX
    var small = -9223372036854775807
    print(big // 7, big % 7, small // 7, small % 7, small / 7)

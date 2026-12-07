# An executable set display `{a, b, c}` is a Set built by inserting the elements in order.


def main():
    var primes = {2, 3, 5, 7, 3}
    print(len(primes), 5 in primes, 4 in primes)
    var names = {String("x"), String("y")}
    print(len(names), String("y") in names)

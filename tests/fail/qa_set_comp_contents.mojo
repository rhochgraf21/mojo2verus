# expect-stage: verus
# A set comprehension's loops state only their bounds: nothing is proved about the result, so even this true
# fact about its size does not verify.


def main():
    var s = {x % 3 for x in range(6)}
    prove(len(s) == 3)
    print(len(s))

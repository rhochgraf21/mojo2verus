# Overloads with and without compile-time parameters: Mojo picks the applicable one without (`f(1)` calls
# `f(x: Int)`, not `f[T: Intable](x: T)`), and the generic one when only it applies or it is named explicitly.

def shortest_signature(x: Int) -> String:
    return "no-parameters"

def shortest_signature[T: Intable](x: T) -> String:
    return "one-parameter"

def main():
    print(shortest_signature(1), shortest_signature(UInt8(2)), shortest_signature[Int](3))

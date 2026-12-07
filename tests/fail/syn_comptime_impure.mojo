# expect-stage: translate
# expect-error: is not a pure expression
# Mojo evaluates `Noisy(1)` once (printing "built 1" once); substituting it at each use would print it twice, so a
# comptime value is accepted only when it translates as a specification (no effects).
struct Noisy(ImplicitlyCopyable):
    var v: Int

    def __init__(out self, v: Int):
        print("built", v)
        self.v = v


comptime N = Noisy(1)


def main():
    print(N.v, N.v)

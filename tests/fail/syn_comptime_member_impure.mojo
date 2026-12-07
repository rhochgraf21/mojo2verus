# expect-stage: translate
# expect-error: is not a pure expression
# A struct-member comptime value is evaluated once by Mojo, like a module-level one: an initializer with an effect
# cannot be substituted at each use.
struct Noisy(ImplicitlyCopyable):
    var v: Int

    comptime ONE = Noisy(1)

    def __init__(out self, v: Int):
        print("built", v)
        self.v = v


def main():
    print(Noisy.ONE.v, Noisy.ONE.v)

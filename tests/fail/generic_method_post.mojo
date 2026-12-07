# expect-error: postcondition not satisfied
@fieldwise_init
struct Box(Copyable):
    var x: Int

    @requires(self.x >= 0 and self.x <= 100)
    @ensures(result > self.x)
    def add[k: Int](self) -> Int:
        return self.x + k


def main():
    var b = Box(3)
    print(b.add[0]())

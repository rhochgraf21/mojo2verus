@fieldwise_init
struct Point(Copyable):
    var x: Int
    var y: Int

    @requires(self.x < 1000 and self.y < 1000 and self.x > -1000 and self.y > -1000)
    @ensures(result == self.x + self.y)
    def sum(self) -> Int:
        return self.x + self.y

    @requires(self.x < 1000)
    @ensures(self.x == old(self).x + 1 and self.y == old(self).y)
    def move_right(mut self):
        self.x += 1


def main():
    var p = Point(1, 2)
    p.move_right()
    prove(p.x == 2)
    print(p.sum())

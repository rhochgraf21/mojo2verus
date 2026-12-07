# check-flags: --wrapping
# Implicit member references (`.red`, `.gray(40)`, `.red.dimmed()`) resolved from the expected type, walrus on a
# String, a raising call in a `while`/`if` condition (evaluated first, as nothing is short-circuited), untracked
# pointers without an import.
@fieldwise_init
struct Color(ImplicitlyCopyable):
    var r: Int
    comptime red = Color(255)

    @staticmethod
    def gray(level: Int) -> Color:
        return Color(level)

    def dimmed(self) -> Color:
        return Color(self.r // 2)


def brightness(c: Color) -> Int:
    return c.r


@ensures(len(words) == len(old(words)) - 1)
def next_word(mut words: List[String]) raises -> String:
    if len(words) == 0:
        raise Error("none left")
    return words.pop()


def main() raises:
    print(brightness(.red), brightness(.gray(40)), brightness(.red.dimmed()))
    var words: List[String] = ["", "b", "a"]
    var w: String
    while w := next_word(words):
        decreases(len(words))
        print("word", w)
    if next_word(words) == "":
        print("empty")
    var p = Pointer[Int, MutUntrackedOrigin].unsafe_dangling()
    print("done")

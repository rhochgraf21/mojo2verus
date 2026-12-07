# expect-error: aliasing
# Two windows of one list where one is mutable (Mojo rejects it; the translator checks it too).
def copy_into(dst: Span[mut=True, Int, _], src: Span[Int, _]):
    for i in range(len(dst)):
        if i < len(src):
            dst[i] = src[i]


def main():
    var xs: List[Int] = [1, 2, 3, 4]
    copy_into(xs[0:2], xs[2:4])
    print(xs[0])

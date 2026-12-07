# A `try` handler (and code after the `try`) sees what the raising call's `@ensures_err` states, and the normal path
# sees its `@ensures`: the translator's run-once loop pins its error variable, which Verus would otherwise havoc.


@ensures(result == x + 1 and x < 10)
@ensures_err(x >= 10)
def bump(x: Int) raises -> Int:
    if x >= 10:
        raise Error("too big")
    return x + 1


@requires(0 <= n and n < 100)
@ensures(result == (n + 1 if n < 10 else -1))
def call(n: Int) -> Int:
    var r = 0
    try:
        r = bump(n)
    except:
        prove(n >= 10)
        r = -1
    return r


@requires(0 <= n and n < 100)
@ensures(mut_ == (n + 1 if n < 10 else n))
def call_mut(n: Int, mut mut_: Int):
    mut_ = n
    while True:
        invariant(mut_ == n)
        decreases(1)
        try:
            mut_ = bump(mut_)
        except:
            break
        prove(n < 10)
        break


def main():
    print(call(3), call(50))
    var m = 0
    call_mut(4, m)
    print(m)

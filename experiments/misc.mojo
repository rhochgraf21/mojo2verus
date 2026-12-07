def g(x: Int) -> Int:
    var y: Int
    if x > 0:
        y = 1
    else:
        y = 2
    return y

def h(mut a: Int, var b: Int, out c: Int):
    a += 1
    c = b

def raiser(x: Int) raises -> Int:
    if x < 0:
        raise Error("neg")
    return x

def main():
    var q = 1
    var r = h(q, 5)
    print(g(3), q, r)
    try:
        _ = raiser(-1)
    except e:
        print("caught", e)
    for i in range(3):
        print("i", i)
    var f = lambda (z: Int) -> Int: z + q
    print(f(2))

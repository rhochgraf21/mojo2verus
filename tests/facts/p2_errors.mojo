@fieldwise_init
struct MyErr(Copyable, Writable):
    var code: Int

def r1(x: Int) raises -> Int:
    if x < 0:
        raise "neg"
    return x

def r2(x: Int) raises MyErr -> Int:
    if x < 0:
        raise MyErr(7)
    return x

def main() raises:
    try:
        _ = r1(-1)
    except e:
        print("caught:", e)
    try:
        _ = r2(-1)
    except e:
        print("typed:", e.code)
    try:
        print("body")
    except e:
        print("no")
    else:
        print("else")
    finally:
        print("finally")
    raise Error("boom")
